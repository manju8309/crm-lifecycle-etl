
from datetime import date

import pytest

from src.extract import extract_data
from src.transform import (
    clean_email,
    clean_phone,
    clean_date,
    clean_amount,
    clean_country,
    transform_data
)


@pytest.mark.parametrize("raw, expected", [
    (" TEST@Example.COM ", "test@example.com"),
    ("user@example.com", "user@example.com"),
    ("invalid-email", None),
    ("", None),
    ("user@domain", None),
])
def test_email_cleaning(raw, expected):
    assert clean_email(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("+91 98765 43210", "+919876543210"),
    ("(885) 555-6147", "8855556147"),
    ("123", None),
    ("", None),
])
def test_phone_cleaning(raw, expected):
    assert clean_phone(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("2026-11-16", date(2026, 11, 16)),
    ("16/11/2026", date(2026, 11, 16)),
    ("16-Nov-2026", date(2026, 11, 16)),
    ("31/02/2026", None),
    ("invalid", None),
    ("", None),
])
def test_date_cleaning(raw, expected):
    assert clean_date(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("$5,000", 5000.0),
    ("12000", 12000.0),
    ("0", 0.0),
    ("-100", None),
    ("invalid", None),
    ("inf", None),
])
def test_amount_cleaning(raw, expected):
    assert clean_amount(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    (" india ", "India"),
    ("IN", "India"),
    ("US", "USA"),
    ("United States", "USA"),
    ("United Kingdom", "UK"),
])
def test_country_cleaning(raw, expected):
    assert clean_country(raw) == expected


@pytest.fixture(scope="module")
def transformed():
    raw = extract_data()
    cleaned, rejects, mapping = transform_data(raw)
    return raw, cleaned, rejects, mapping


def test_record_reconciliation(transformed):
    raw, cleaned, rejects, mapping = transformed

    raw_count = sum(len(df) for df in raw.values())
    clean_count = sum(len(df) for df in cleaned.values())

    assert raw_count == clean_count + len(rejects)


def test_unique_lead_ids(transformed):
    _, cleaned, _, _ = transformed
    assert cleaned["leads"]["lead_id"].is_unique


def test_unique_emails(transformed):
    _, cleaned, _, _ = transformed
    assert cleaned["leads"]["email"].is_unique


def test_no_orphan_records(transformed):
    _, cleaned, _, _ = transformed

    lead_ids = set(cleaned["leads"]["lead_id"])

    for name in [
        "activities",
        "opportunities",
        "orders",
        "tickets"
    ]:
        assert cleaned[name]["lead_id"].isin(
            lead_ids
        ).all()


def test_no_duplicate_child_ids(transformed):
    _, cleaned, _, _ = transformed

    primary_ids = {
        "activities": "activity_id",
        "opportunities": "opp_id",
        "orders": "order_id",
        "tickets": "ticket_id"
    }

    for table, column in primary_ids.items():
        assert cleaned[table][column].is_unique


def test_mapping_targets_exist(transformed):
    _, cleaned, _, mapping = transformed

    lead_ids = set(cleaned["leads"]["lead_id"])

    assert set(mapping.values()).issubset(lead_ids)


def test_rejection_reasons_present(transformed):
    _, _, rejects, _ = transformed

    assert rejects["reason"].notna().all()
    assert rejects["reason"].str.strip().ne("").all()


def test_no_future_activities(transformed):
    from src.config import REFERENCE_DATE

    _, cleaned, _, _ = transformed

    assert (
        cleaned["activities"]["activity_date"]
        <= REFERENCE_DATE
    ).all()
