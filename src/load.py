
import re
import sqlite3
import logging
from contextlib import closing

import pandas as pd

from src.config import OUTPUT_DIR, DB_PATH, TEAMS
from src.extract import extract_data
from src.transform import transform_data
from src.routing import route_leads

logger = logging.getLogger(__name__)


def load_warehouse(cleaned, routed, rejects, mapping):
    """Rebuild the SQLite warehouse on every run."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    temp_db = DB_PATH.with_suffix(".tmp")

    if temp_db.exists():
        temp_db.unlink()

    mapping_df = pd.DataFrame(
        list(mapping.items()),
        columns=[
            "original_lead_id",
            "canonical_lead_id"
        ]
    )

    tables = {
        **cleaned,
        "routed_leads": routed,
        "rejects": rejects,
        "lead_mapping": mapping_df
    }

    try:
        # Explicitly close the SQLite connection.
        # Prevents Windows file-locking errors.
        with closing(sqlite3.connect(temp_db)) as conn:

            for name, df in tables.items():

                df.to_sql(
                    name,
                    conn,
                    if_exists="replace",
                    index=False
                )

                logger.info(
                    "Loaded table %s: %d rows",
                    name,
                    len(df)
                )

            primary_ids = {
                "leads": "lead_id",
                "activities": "activity_id",
                "opportunities": "opp_id",
                "orders": "order_id",
                "tickets": "ticket_id",
                "routed_leads": "lead_id",
                "lead_mapping": "original_lead_id"
            }

            for table, column in primary_ids.items():

                conn.execute(
                    f"CREATE UNIQUE INDEX "
                    f"idx_{table}_id "
                    f"ON {table}({column})"
                )

            for table in [
                "activities",
                "opportunities",
                "orders",
                "tickets"
            ]:

                conn.execute(
                    f"CREATE INDEX idx_{table}_lead "
                    f"ON {table}(lead_id)"
                )

                orphan_count = conn.execute(
                    f"""
                    SELECT COUNT(*)
                    FROM {table} c
                    LEFT JOIN leads l
                    ON c.lead_id = l.lead_id
                    WHERE l.lead_id IS NULL
                    """
                ).fetchone()[0]

                if orphan_count:
                    raise ValueError(
                        f"{table}: {orphan_count} orphan records"
                    )

            conn.execute("""
                CREATE INDEX idx_routing_team_priority
                ON routed_leads(assigned_team, priority)
            """)

            integrity = conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if integrity != "ok":
                raise ValueError(integrity)

            conn.commit()

        # Connection is fully closed before replacement.
        temp_db.replace(DB_PATH)

    except Exception:

        # Clean up temporary database without hiding
        # the original error.
        try:
            if temp_db.exists():
                temp_db.unlink()

        except OSError as cleanup_error:
            logger.warning(
                "Temporary database cleanup failed: %s",
                cleanup_error
            )

        logger.exception("Warehouse loading failed")
        raise

    logger.info("Warehouse saved: %s", DB_PATH)


def export_outputs(routed, rejects, mapping):
    """Generate team queues and audit files."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    queue_dir = OUTPUT_DIR / "team_queues"
    queue_dir.mkdir(parents=True, exist_ok=True)

    routed.to_csv(
        OUTPUT_DIR / "routed_leads.csv",
        index=False
    )

    rejects.to_csv(
        OUTPUT_DIR / "rejects.csv",
        index=False
    )

    pd.DataFrame(
        list(mapping.items()),
        columns=[
            "original_lead_id",
            "canonical_lead_id"
        ]
    ).to_csv(
        OUTPUT_DIR / "lead_mapping.csv",
        index=False
    )

    total_exported = 0

    for team in TEAMS:

        queue = routed[
            routed["assigned_team"] == team
        ].copy()

        queue = queue.sort_values(
            ["priority", "lead_score", "lead_id"],
            ascending=[True, False, True]
        )

        filename = re.sub(
            r"[^a-z0-9]+",
            "_",
            team.lower()
        ).strip("_")

        queue.to_csv(
            queue_dir / f"{filename}.csv",
            index=False
        )

        total_exported += len(queue)

        logger.info(
            "Exported queue %s: %d leads",
            team,
            len(queue)
        )

    if total_exported != len(routed):
        raise ValueError(
            "Team queue counts do not reconcile"
        )

    logger.info(
        "Total queue records: %d",
        total_exported
    )


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s - %(message)s"
    )

    datasets = extract_data()

    cleaned, rejects, mapping = transform_data(datasets)

    routed = route_leads(cleaned)

    load_warehouse(
        cleaned, routed, rejects, mapping
    )

    export_outputs(
        routed, rejects, mapping
    )

    print("\nLOAD COMPLETED SUCCESSFULLY")
    print(f"Database: {DB_PATH}")
    print(f"Total routed leads: {len(routed)}")
    print(f"Total excluded records: {len(rejects)}")
    print(f"Team queue files: {len(TEAMS)}")
