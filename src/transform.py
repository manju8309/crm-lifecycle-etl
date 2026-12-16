
import re
import json
import logging
from datetime import datetime

import pandas as pd

from src.config import REFERENCE_DATE, OUTPUT_DIR
from src.extract import extract_data

logger = logging.getLogger(__name__)


def clean_email(value):
    value = str(value).strip().lower()

    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        return value

    return None


def clean_phone(value):
    value = str(value).strip()
    digits = re.sub(r"\D", "", value)

    if 10 <= len(digits) <= 15:
        return ("+" if value.startswith("+") else "") + digits

    return None


def clean_date(value):
    value = str(value).strip()

    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return None


def clean_amount(value):
    try:
        amount = float(
            str(value).replace("$", "").replace(",", "").strip()
        )

        if amount >= 0 and amount != float("inf"):
            return amount

    except (ValueError, TypeError):
        pass

    return None


def clean_country(value):
    value = str(value).strip().upper()

    mapping = {
        "IN": "India",
        "IND": "India",
        "INDIA": "India",
        "US": "USA",
        "USA": "USA",
        "UNITED STATES": "USA",
        "UNITED STATES OF AMERICA": "USA",
        "UK": "UK",
        "GB": "UK",
        "GBR": "UK",
        "UNITED KINGDOM": "UK",
        "UAE": "UAE",
        "UNITED ARAB EMIRATES": "UAE",
        "CA": "Canada",
        "CANADA": "Canada",
        "AU": "Australia",
        "AUSTRALIA": "Australia",
    }

    return mapping.get(value, value.title() or "Unknown")


def transform_data(datasets):
    cleaned = {}
    rejects = []
    lead_mapping = {}
    valid_leads = []

    def reject(dataset, row, reason):
        rejects.append({
            "dataset": dataset,
            "record_id": next(iter(row.values())),
            "reason": reason,
            "raw_record": json.dumps(row, default=str)
        })

    # Clean lead records
    valid_statuses = {
        "New", "Working", "Qualified",
        "Converted", "Lost", "Disqualified"
    }

    for raw in datasets["leads"].to_dict("records"):
        row = {
            key: str(value).strip()
            for key, value in raw.items()
        }

        row["email"] = clean_email(row["email"])
        row["phone"] = clean_phone(row["phone"])
        row["created_date"] = clean_date(row["created_date"])
        row["lead_status"] = row["lead_status"].title()
        row["country"] = clean_country(row["country"])

        row["first_name"] = row["first_name"].title()
        row["last_name"] = row["last_name"].title()

        size = pd.to_numeric(
            row["company_size"], errors="coerce"
        )

        row["company_size"] = (
            int(size)
            if pd.notna(size) and size >= 0 and size % 1 == 0
            else None
        )

        if not row["lead_id"]:
            reject("leads", raw, "Missing lead ID")
            continue

        if row["email"] is None:
            reject("leads", raw, "Invalid or missing email")
            continue

        if row["created_date"] is None:
            reject("leads", raw, "Invalid created date")
            continue

        if row["created_date"] > REFERENCE_DATE:
            reject("leads", raw, "Future created date")
            continue

        if row["lead_status"] not in valid_statuses:
            reject("leads", raw, "Invalid lead status")
            continue

        valid_leads.append(row)

    # Deduplicate leads by normalized email.
    # Keep the oldest valid lead as canonical.
    valid_leads.sort(
        key=lambda row: (
            row["created_date"],
            row["lead_id"]
        )
    )

    canonical_leads = []
    email_mapping = {}

    for row in valid_leads:
        lead_id = row["lead_id"]
        email = row["email"]

        if email in email_mapping:
            canonical_id = email_mapping[email]
            lead_mapping[lead_id] = canonical_id

            reject(
                "leads",
                row,
                f"Duplicate email; merged into {canonical_id}"
            )

        elif lead_id in lead_mapping:
            reject("leads", row, "Duplicate lead ID")

        else:
            email_mapping[email] = lead_id
            lead_mapping[lead_id] = lead_id
            canonical_leads.append(row)

    cleaned["leads"] = pd.DataFrame(
        canonical_leads,
        columns=datasets["leads"].columns
    )

    # Clean and remap child records
    child_config = {
        "activities": {
            "id": "activity_id",
            "dates": ["activity_date"],
            "future_check": ["activity_date"],
            "categories": {
                "activity_type": {
                    "web_visit", "email_open",
                    "form_submit", "call",
                    "meeting", "demo_request"
                }
            }
        },
        "opportunities": {
            "id": "opp_id",
            "dates": ["close_date"],
            "future_check": [],
            "categories": {
                "stage": {
                    "Qualification", "Proposal",
                    "Negotiation", "Closed Won",
                    "Closed Lost"
                }
            }
        },
        "orders": {
            "id": "order_id",
            "dates": ["order_date", "contract_end_date"],
            "future_check": ["order_date"],
            "categories": {}
        },
        "tickets": {
            "id": "ticket_id",
            "dates": ["opened_date"],
            "future_check": ["opened_date"],
            "categories": {
                "status": {
                    "Open", "Pending", "Escalated", "Closed"
                },
                "severity": {"Low", "Medium", "High"}
            }
        }
    }

    for name, config in child_config.items():
        valid_rows = []
        seen_ids = set()

        for raw in datasets[name].to_dict("records"):
            row = {
                key: str(value).strip()
                for key, value in raw.items()
            }

            record_id = row[config["id"]]

            if not record_id:
                reject(name, raw, "Missing record ID")
                continue

            if record_id in seen_ids:
                reject(name, raw, "Duplicate record ID")
                continue

            if row["lead_id"] not in lead_mapping:
                reject(name, raw, "Missing or rejected parent lead")
                continue

            row["lead_id"] = lead_mapping[row["lead_id"]]

            reason = None

            for column in config["dates"]:
                row[column] = clean_date(row[column])

                if row[column] is None:
                    reason = f"Invalid date: {column}"
                    break

            if reason is None:
                for column in config["future_check"]:
                    if row[column] > REFERENCE_DATE:
                        reason = f"Future date: {column}"
                        break

            if reason:
                reject(name, raw, reason)
                continue

            if "amount" in row:
                row["amount"] = clean_amount(row["amount"])

                if row["amount"] is None:
                    reject(name, raw, "Invalid amount")
                    continue

            for column, allowed in config["categories"].items():
                row[column] = (
                    row[column].lower()
                    if column == "activity_type"
                    else row[column].title()
                )

                if row[column] not in allowed:
                    reason = f"Invalid category: {column}"
                    break

            if reason:
                reject(name, raw, reason)
                continue

            if name == "orders":
                if row["contract_end_date"] < row["order_date"]:
                    reject(name, raw, "Contract ends before order")
                    continue

            if name == "opportunities":
                if (
                    row["stage"] in {"Closed Won", "Closed Lost"}
                    and row["close_date"] > REFERENCE_DATE
                ):
                    reject(name, raw, "Future actual close date")
                    continue

            seen_ids.add(record_id)
            valid_rows.append(row)

        cleaned[name] = pd.DataFrame(
            valid_rows,
            columns=datasets[name].columns
        )

    rejects_df = pd.DataFrame(
        rejects,
        columns=[
            "dataset",
            "record_id",
            "reason",
            "raw_record"
        ]
    )

    for name, df in cleaned.items():
        logger.info(
            "%s: raw=%d, clean=%d, excluded=%d",
            name,
            len(datasets[name]),
            len(df),
            len(datasets[name]) - len(df)
        )

    return cleaned, rejects_df, lead_mapping


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s - %(message)s"
    )

    datasets = extract_data()

    cleaned, rejects, lead_mapping = transform_data(datasets)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rejects.to_csv(
        OUTPUT_DIR / "rejects.csv",
        index=False
    )

    pd.DataFrame(
        list(lead_mapping.items()),
        columns=["original_lead_id", "canonical_lead_id"]
    ).to_csv(
        OUTPUT_DIR / "lead_mapping.csv",
        index=False
    )

    print("\nTRANSFORMATION SUMMARY")
    print("=" * 50)

    for name, df in cleaned.items():
        print(f"{name}: {len(df)} clean records")

    print(f"\nTotal excluded records: {len(rejects)}")

    print("\nRejection reasons:")
    print(rejects["reason"].value_counts().to_string())

    print("\nTransformation completed successfully.")
