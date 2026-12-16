
from datetime import timedelta

import pandas as pd
import pytest

from src.config import (
    REFERENCE_DATE,
    ACTIVITY_WEIGHTS,
    TEAMS
)

from src.extract import extract_data
from src.transform import transform_data

from src.routing import (
    calculate_score,
    classify_lead,
    route_leads
)


def make_lead(company_size=150, status="New"):
    return {
        "lead_id": "TEST001",
        "company_size": company_size,
        "created_date": REFERENCE_DATE - timedelta(days=5),
        "lead_status": status
    }


def make_activities(types=None, days_ago=5):
    return pd.DataFrame(
        [
            {
                "activity_type": activity,
                "activity_date": (
                    REFERENCE_DATE
                    - timedelta(days=days_ago)
                )
            }
            for activity in (types or [])
        ],
        columns=["activity_type", "activity_date"]
    )


def make_opportunities(stages=None):
    return pd.DataFrame(
        [{"stage": stage} for stage in (stages or [])],
        columns=["stage"]
    )


def make_orders(days_ago=None, renewal_days=100):
    rows = []

    if days_ago is not None:
        rows.append({
            "amount": 5000,
            "order_date": (
                REFERENCE_DATE - timedelta(days=days_ago)
            ),
            "contract_end_date": (
                REFERENCE_DATE + timedelta(days=renewal_days)
            )
        })

    return pd.DataFrame(
        rows,
        columns=[
            "amount",
            "order_date",
            "contract_end_date"
        ]
    )


def make_tickets(status=None, severity="High"):
    rows = []

    if status:
        rows.append({
            "status": status,
            "severity": severity
        })

    return pd.DataFrame(
        rows,
        columns=["status", "severity"]
    )


def classify(
    lead=None,
    activities=None,
    opportunities=None,
    orders=None,
    tickets=None
):
    return classify_lead(
        lead if lead is not None else make_lead(),
        activities if activities is not None
        else make_activities(),
        opportunities if opportunities is not None
        else make_opportunities(),
        orders if orders is not None
        else make_orders(),
        tickets if tickets is not None
        else make_tickets()
    )


def test_activity_score():
    activities = make_activities(
        ["web_visit", "demo_request"]
    )

    expected = (
        ACTIVITY_WEIGHTS["web_visit"]
        + ACTIVITY_WEIGHTS["demo_request"]
    )

    assert calculate_score(activities) == expected


def test_subscriber():
    result = classify()
    assert result["lifecycle_stage"] == "Subscriber"
    assert result["assigned_team"] == "Marketing Nurture"


def test_mql():
    result = classify(
        activities=make_activities(["demo_request"])
    )

    assert result["lifecycle_stage"] == "MQL"


def test_sql():
    result = classify(
        activities=make_activities(
            ["demo_request", "demo_request"]
        )
    )

    assert result["lifecycle_stage"] == "SQL"
    assert result["assigned_team"] == "Inside Sales"


def test_enterprise_sales():
    result = classify(
        lead=make_lead(company_size=1000),
        opportunities=make_opportunities(["Proposal"])
    )

    assert result["lifecycle_stage"] == "Opportunity"
    assert result["assigned_team"] == "Enterprise Sales"


def test_customer_onboarding():
    result = classify(
        orders=make_orders(days_ago=10)
    )

    assert result["lifecycle_stage"] == "Customer - Onboarding"


def test_customer_active():
    result = classify(
        orders=make_orders(days_ago=60)
    )

    assert result["assigned_team"] == "Account Management"


def test_customer_renewal():
    result = classify(
        orders=make_orders(
            days_ago=100,
            renewal_days=15
        )
    )

    assert result["assigned_team"] == "Renewals"
    assert result["priority"] == "P1"


def test_expired_customer():
    result = classify(
        orders=make_orders(
            days_ago=100,
            renewal_days=-10
        )
    )

    assert result["assigned_team"] == "Win-back"


def test_support_overrides_renewal():
    result = classify(
        orders=make_orders(
            days_ago=100,
            renewal_days=10
        ),
        tickets=make_tickets("Open", "High")
    )

    assert result["assigned_team"] == "Service"
    assert result["priority"] == "P1"


def test_closed_ticket_does_not_override():
    result = classify(
        orders=make_orders(
            days_ago=100,
            renewal_days=10
        ),
        tickets=make_tickets("Closed", "High")
    )

    assert result["assigned_team"] == "Renewals"


def test_dormant_lead():
    result = classify(
        activities=make_activities(
            ["web_visit"],
            days_ago=100
        )
    )

    assert result["assigned_team"] == "Reactivation"


def test_lost_lead():
    result = classify(
        lead=make_lead(status="Lost")
    )

    assert result["assigned_team"] == "Win-back"


@pytest.fixture(scope="module")
def routed_data():
    cleaned, _, _ = transform_data(extract_data())
    return cleaned, route_leads(cleaned)


def test_every_lead_routed(routed_data):
    cleaned, routed = routed_data
    assert len(routed) == len(cleaned["leads"])


def test_unique_routing(routed_data):
    _, routed = routed_data
    assert routed["lead_id"].is_unique


def test_valid_teams(routed_data):
    _, routed = routed_data
    assert routed["assigned_team"].isin(TEAMS).all()


def test_valid_priorities(routed_data):
    _, routed = routed_data
    assert routed["priority"].isin(
        ["P1", "P2", "P3"]
    ).all()


def test_routing_reasons(routed_data):
    _, routed = routed_data

    assert routed["routing_reason"].notna().all()
    assert routed["routing_reason"].str.strip().ne("").all()
