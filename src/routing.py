import pandas as pd

from src.config import (
    REFERENCE_DATE,
    ACTIVITY_WEIGHTS,
    MQL_THRESHOLD,
    SQL_THRESHOLD,
    ENTERPRISE_SIZE,
    RENEWAL_WINDOW_DAYS,
    ONBOARDING_WINDOW_DAYS,
    DORMANT_DAYS,
    OUTPUT_DIR,
)
from src.extract import extract_data
from src.transform import transform_data


def calculate_score(activities):
    """Calculate lead score from valid activities."""

    return int(
        activities["activity_type"]
        .map(ACTIVITY_WEIGHTS)
        .fillna(0)
        .sum()
    )


def sales_team(lead):
    """Choose sales team based on company size."""

    size = lead["company_size"]

    if pd.notna(size) and size >= ENTERPRISE_SIZE:
        return "Enterprise Sales"

    return "Inside Sales"


def classify_lead(lead, activities, opportunities,
                  orders, tickets):

    score = calculate_score(activities)

    lifetime_value = float(orders["amount"].sum())

    last_activity = (
        activities["activity_date"].max()
        if not activities.empty
        else lead["created_date"]
    )

    days_inactive = (
        REFERENCE_DATE - last_activity
    ).days

    open_tickets = tickets[
        tickets["status"].isin(
            ["Open", "Pending", "Escalated"]
        )
    ]

    high_tickets = open_tickets[
        open_tickets["severity"] == "High"
    ]

    active_opportunities = opportunities[
        opportunities["stage"].isin(
            ["Qualification", "Proposal", "Negotiation"]
        )
    ]

    lost_opportunities = opportunities[
        opportunities["stage"] == "Closed Lost"
    ]

    result = {
        "lead_id": lead["lead_id"],
        "lead_score": score,
        "lifetime_value": lifetime_value,
        "last_activity_date": last_activity,
        "days_inactive": days_inactive,
        "open_ticket_count": len(open_tickets),
        "high_ticket_count": len(high_tickets),
        "reference_date": REFERENCE_DATE,
        "contract_end_date": None,
        "days_to_renewal": None,
    }

    def assign(stage, team, priority, reason):
        return {
            **result,
            "lifecycle_stage": stage,
            "assigned_team": team,
            "priority": priority,
            "routing_reason": reason,
        }

    is_customer = not orders.empty

    # Customer lifecycle rules
    if is_customer:

        if not orders.empty:

            latest_order = orders.sort_values(
                ["contract_end_date", "order_date"],
                ascending=False
            ).iloc[0]

            contract_end = latest_order["contract_end_date"]

            days_to_renewal = (
                contract_end - REFERENCE_DATE
            ).days

            days_since_order = (
                REFERENCE_DATE - latest_order["order_date"]
            ).days

            result["contract_end_date"] = contract_end
            result["days_to_renewal"] = days_to_renewal

        # Rule 1: Customer support takes precedence
        if not open_tickets.empty:

            urgent = (
                not high_tickets.empty
                or open_tickets["status"]
                .eq("Escalated").any()
            )

            return assign(
                "Customer - Support",
                "Service",
                "P1" if urgent else "P2",
                f"{len(open_tickets)} unresolved support tickets"
            )

        if not orders.empty:

            # Rule 2: Expired contract
            if days_to_renewal < 0:
                return assign(
                    "Customer - Expired",
                    "Win-back",
                    "P2",
                    f"Contract expired {-days_to_renewal} days ago"
                )

            # Rule 3: Renewal window
            if days_to_renewal <= RENEWAL_WINDOW_DAYS:
                return assign(
                    "Customer - Renewal Due",
                    "Renewals",
                    "P1",
                    f"Contract expires in {days_to_renewal} days"
                )

            # Rule 4: Recent customer
            if days_since_order <= ONBOARDING_WINDOW_DAYS:
                return assign(
                    "Customer - Onboarding",
                    "Customer Success (Onboarding)",
                    "P2",
                    f"Order placed {days_since_order} days ago"
                )

        # Rule 5: Existing customer
        return assign(
            "Customer - Active",
            "Account Management",
            "P3",
            "Existing customer without urgent action"
        )

    # Rule 6: Active sales opportunity
    if not active_opportunities.empty:
        return assign(
            "Opportunity",
            sales_team(lead),
            "P1",
            f"{len(active_opportunities)} active sales opportunities"
        )

    # Rule 7: Lost lead
    if (
        lead["lead_status"] in {"Lost", "Disqualified"}
        or not lost_opportunities.empty
    ):
        return assign(
            "Lost",
            "Win-back",
            "P3",
            "Lost or disqualified sales lead"
        )

    # Rule 8: Dormant lead
    if days_inactive >= DORMANT_DAYS:
        return assign(
            "Dormant",
            "Reactivation",
            "P3",
            f"No activity for {days_inactive} days"
        )

    # Rule 9: Sales Qualified Lead
    if score >= SQL_THRESHOLD:
        return assign(
            "SQL",
            sales_team(lead),
            "P1",
            f"Lead score {score} meets SQL threshold"
        )

    # Rule 10: Marketing Qualified Lead
    if score >= MQL_THRESHOLD:
        return assign(
            "MQL",
            "Marketing Nurture",
            "P2",
            f"Lead score {score} meets MQL threshold"
        )

    # Rule 11: Default lifecycle stage
    return assign(
        "Subscriber",
        "Marketing Nurture",
        "P3",
        f"Lead score {score} below MQL threshold"
    )


def route_leads(cleaned):

    results = []

    for lead in cleaned["leads"].to_dict("records"):

        lead_id = lead["lead_id"]

        related = {
            name: cleaned[name][
                cleaned[name]["lead_id"] == lead_id
            ]
            for name in [
                "activities",
                "opportunities",
                "orders",
                "tickets"
            ]
        }

        result = classify_lead(
            lead,
            related["activities"],
            related["opportunities"],
            related["orders"],
            related["tickets"]
        )

        results.append(result)

    routing = pd.DataFrame(results)

    final = cleaned["leads"].merge(
        routing,
        on="lead_id",
        how="left",
        validate="one_to_one"
    )

    assert len(final) == len(cleaned["leads"])
    assert final["lead_id"].is_unique
    assert final["assigned_team"].notna().all()
    assert final["lifecycle_stage"].notna().all()

    return final


if __name__ == "__main__":

    datasets = extract_data()

    cleaned, rejects, mapping = transform_data(datasets)

    routed = route_leads(cleaned)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    routed.to_csv(
        OUTPUT_DIR / "routed_leads.csv",
        index=False
    )

    print("\nLIFECYCLE CLASSIFICATION")
    print("=" * 50)

    print(
        routed["lifecycle_stage"]
        .value_counts()
        .to_string()
    )

    print("\nTEAM WORKLOAD")
    print("=" * 50)

    print(
        routed["assigned_team"]
        .value_counts()
        .to_string()
    )

    print("\nPRIORITY DISTRIBUTION")
    print("=" * 50)

    print(
        routed["priority"]
        .value_counts()
        .to_string()
    )

    print(f"\nTotal routed leads: {len(routed)}")

    print("Routing completed successfully.")
import pandas as pd

from src.config import (
    REFERENCE_DATE,
    ACTIVITY_WEIGHTS,
    MQL_THRESHOLD,
    SQL_THRESHOLD,
    ENTERPRISE_SIZE,
    RENEWAL_WINDOW_DAYS,
    ONBOARDING_WINDOW_DAYS,
    DORMANT_DAYS,
    OUTPUT_DIR,
)