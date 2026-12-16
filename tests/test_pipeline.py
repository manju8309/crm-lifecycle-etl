
import sqlite3
from contextlib import closing

import pandas as pd
import pytest

from src.extract import extract_data
from src.transform import transform_data
from src.routing import route_leads
from src.config import TEAMS
from src import load


@pytest.fixture
def pipeline_output(tmp_path, monkeypatch):

    monkeypatch.setattr(load, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(
        load,
        "DB_PATH",
        tmp_path / "warehouse.db"
    )

    cleaned, rejects, mapping = transform_data(
        extract_data()
    )

    routed = route_leads(cleaned)

    load.load_warehouse(
        cleaned, routed, rejects, mapping
    )

    load.export_outputs(
        routed, rejects, mapping
    )

    return tmp_path, cleaned, routed, rejects, mapping


def test_database_created(pipeline_output):
    path, *_ = pipeline_output
    assert (path / "warehouse.db").exists()


def test_database_integrity(pipeline_output):
    path, *_ = pipeline_output

    with closing(
        sqlite3.connect(path / "warehouse.db")
    ) as conn:

        result = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        assert result == "ok"


def test_team_queue_count(pipeline_output):
    path, *_ = pipeline_output

    files = list(
        (path / "team_queues").glob("*.csv")
    )

    assert len(files) == len(TEAMS)


def test_team_queue_reconciliation(pipeline_output):
    path, _, routed, _, _ = pipeline_output

    files = list(
        (path / "team_queues").glob("*.csv")
    )

    queues = pd.concat(
        [pd.read_csv(file) for file in files],
        ignore_index=True
    )

    assert len(queues) == len(routed)
    assert queues["lead_id"].is_unique

    assert set(queues["lead_id"]) == set(
        routed["lead_id"]
    )


def test_idempotent_load(pipeline_output):
    path, cleaned, routed, rejects, mapping = (
        pipeline_output
    )

    def snapshot():
        with closing(
            sqlite3.connect(path / "warehouse.db")
        ) as conn:

            tables = [
                "leads",
                "activities",
                "opportunities",
                "orders",
                "tickets",
                "routed_leads",
                "rejects",
                "lead_mapping"
            ]

            return {
                table: conn.execute(
                    f"SELECT * FROM {table} ORDER BY rowid"
                ).fetchall()
                for table in tables
            }

    before = snapshot()

    load.load_warehouse(
        cleaned, routed, rejects, mapping
    )

    after = snapshot()

    assert before == after
