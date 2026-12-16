
import pandas as pd

from src.extract import extract_data


def profile_data():
    datasets = extract_data()

    for name, df in datasets.items():
        print("\n" + "=" * 65)
        print(f"DATASET: {name.upper()}")
        print("=" * 65)

        print(f"Total rows: {len(df)}")
        print(f"Total columns: {len(df.columns)}")
        print(f"Duplicate rows: {df.duplicated().sum()}")

        # Identify blank values
        print("\nMissing values:")

        for column in df.columns:
            missing = df[column].str.strip().eq("").sum()

            if missing > 0:
                print(f"  {column}: {missing}")

        # Identify duplicate primary IDs
        id_column = df.columns[0]

        print(
            f"\nDuplicate {id_column}: "
            f"{df[id_column].duplicated().sum()}"
        )

        # Inspect categorical values
        categorical_columns = [
            "country",
            "lead_status",
            "activity_type",
            "stage",
            "status",
            "severity",
            "source",
            "company_size",
        ]

        for column in categorical_columns:
            if column in df.columns:
                print(f"\nValues in {column}:")
                print(df[column].value_counts().to_string())

    leads = datasets["leads"].copy()

    # Inspect email quality
    emails = leads["email"].str.strip().str.lower()

    valid_email = emails.str.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        na=False
    )

    print("\n" + "=" * 65)
    print("LEAD DATA QUALITY")
    print("=" * 65)

    print(f"Invalid or missing emails: {(~valid_email).sum()}")

    print(
        "Duplicate valid emails:",
        emails[valid_email].duplicated().sum()
    )

    # Inspect orphan child records
    lead_ids = set(leads["lead_id"].str.strip())

    print("\nOrphan child records:")

    for name in [
        "activities",
        "opportunities",
        "orders",
        "tickets",
    ]:
        df = datasets[name]

        orphan_count = (
            ~df["lead_id"].str.strip().isin(lead_ids)
        ).sum()

        print(f"  {name}: {orphan_count}")


if __name__ == "__main__":
    profile_data()
