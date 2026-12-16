
import json
import logging
import time
from datetime import datetime

from src.config import (
    OUTPUT_DIR,
    LOG_DIR,
    DB_PATH,
    REFERENCE_DATE,
    TEAMS
)

from src.extract import extract_data
from src.transform import transform_data
from src.routing import route_leads
from src.load import load_warehouse, export_outputs


def setup_logging():

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    log_file = LOG_DIR / (
        f"pipeline_{datetime.now():%Y%m%d_%H%M%S_%f}.log"
    )

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler()
        ],
        force=True
    )

    return log_file


def run_pipeline():

    start_time = time.perf_counter()

    log_file = setup_logging()

    logger = logging.getLogger(__name__)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("=" * 60)
    logger.info("CRM LIFECYCLE ETL PIPELINE STARTED")
    logger.info("Reference date: %s", REFERENCE_DATE)
    logger.info("=" * 60)

    try:

        # Stage 1: Extract
        logger.info("STAGE 1: EXTRACT")

        datasets = extract_data()

        raw_count = sum(
            len(df) for df in datasets.values()
        )

        # Stage 2: Transform
        logger.info("STAGE 2: TRANSFORM")

        cleaned, rejects, mapping = transform_data(
            datasets
        )

        clean_count = sum(
            len(df) for df in cleaned.values()
        )

        # Validate record reconciliation
        if raw_count != clean_count + len(rejects):
            raise ValueError(
                "Raw and cleaned record counts do not reconcile"
            )

        # Stage 3: Lifecycle classification
        logger.info("STAGE 3: LIFECYCLE AND ROUTING")

        routed = route_leads(cleaned)

        if len(routed) != len(cleaned["leads"]):
            raise ValueError("Routing count mismatch")

        if not routed["lead_id"].is_unique:
            raise ValueError("Duplicate routed lead IDs")

        if not routed["assigned_team"].isin(TEAMS).all():
            raise ValueError("Unknown assigned team")

        if not routed["priority"].isin(
            ["P1", "P2", "P3"]
        ).all():
            raise ValueError("Invalid priority")

        if routed["routing_reason"].fillna("").str.strip().eq("").any():
            raise ValueError("Missing routing reason")

        # Stage 4: Load
        logger.info("STAGE 4: LOAD WAREHOUSE")

        load_warehouse(
            cleaned,
            routed,
            rejects,
            mapping
        )

        # Stage 5: Export
        logger.info("STAGE 5: EXPORT TEAM QUEUES")

        export_outputs(
            routed,
            rejects,
            mapping
        )

        duration = round(
            time.perf_counter() - start_time,
            3
        )

        # Generate run summary
        summary = {
            "status": "success",
            "reference_date": str(REFERENCE_DATE),
            "run_timestamp": datetime.now().isoformat(),
            "duration_seconds": duration,
            "raw_records": raw_count,
            "clean_records": clean_count,
            "excluded_records": len(rejects),
            "retention_rate_pct": round(
                clean_count / raw_count * 100, 2
            ) if raw_count else 0,
            "routed_leads": len(routed),
            "team_queue_files": len(TEAMS),
            "dataset_counts": {
                name: {
                    "raw": len(datasets[name]),
                    "clean": len(cleaned[name]),
                    "excluded": (
                        len(datasets[name])
                        - len(cleaned[name])
                    )
                }
                for name in datasets
            },
            "lifecycle_distribution": {
                str(key): int(value)
                for key, value in routed[
                    "lifecycle_stage"
                ].value_counts().items()
            },
            "team_distribution": {
                str(key): int(value)
                for key, value in routed[
                    "assigned_team"
                ].value_counts().items()
            },
            "priority_distribution": {
                str(key): int(value)
                for key, value in routed[
                    "priority"
                ].value_counts().items()
            }
        }

        summary_path = OUTPUT_DIR / "run_summary.json"

        with open(
            summary_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(summary, file, indent=4)

        logger.info("=" * 60)
        logger.info("PIPELINE COMPLETED SUCCESSFULLY")
        logger.info("Raw records: %d", raw_count)
        logger.info("Clean records: %d", clean_count)
        logger.info("Excluded records: %d", len(rejects))
        logger.info("Routed leads: %d", len(routed))
        logger.info("Team queues: %d", len(TEAMS))
        logger.info("Duration: %.3f seconds", duration)
        logger.info("Database: %s", DB_PATH)
        logger.info("Summary: %s", summary_path)
        logger.info("Log file: %s", log_file)
        logger.info("=" * 60)

        return summary

    except Exception:

        logger.exception("PIPELINE FAILED")
        raise


if __name__ == "__main__":
    run_pipeline()
