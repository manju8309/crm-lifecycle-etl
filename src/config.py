
from pathlib import Path
from datetime import date

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "outputs"
LOG_DIR = BASE_DIR / "logs"

DB_PATH = OUTPUT_DIR / "crm_warehouse.db"

# Reference date specified in the assignment
REFERENCE_DATE = date(2026, 11, 16)

# Input datasets
INPUT_FILES = {
    "leads": "leads.csv",
    "activities": "activities.csv",
    "opportunities": "opportunities.csv",
    "orders": "orders.csv",
    "tickets": "tickets.csv",
}

# Proposed business thresholds
MQL_THRESHOLD = 30
SQL_THRESHOLD = 60
ENTERPRISE_SIZE = 500
RENEWAL_WINDOW_DAYS = 30
ONBOARDING_WINDOW_DAYS = 30
DORMANT_DAYS = 90

# Activity scoring weights
ACTIVITY_WEIGHTS = {
    "web_visit": 2,
    "email_open": 3,
    "form_submit": 10,
    "call": 10,
    "meeting": 20,
    "demo_request": 30,
}

TEAMS = [
    "Inside Sales",
    "Enterprise Sales",
    "Customer Success (Onboarding)",
    "Service",
    "Renewals",
    "Win-back",
    "Account Management",
    "Marketing Nurture",
    "Reactivation",
]
