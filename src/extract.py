
import logging
import pandas as pd

from src.config import RAW_DIR, INPUT_FILES

logger = logging.getLogger(__name__)


def extract_data():
    """Extract all five raw CRM datasets."""

    datasets = {}

    for name, filename in INPUT_FILES.items():

        file_path = RAW_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Required file not found: {file_path}"
            )

        df = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False
        )

        datasets[name] = df

        logger.info(
            "Extracted %s: %d rows",
            name,
            len(df)
        )

    return datasets


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s - %(message)s"
    )

    datasets = extract_data()

    for name, df in datasets.items():

        print(f"\nDataset: {name}")
        print(f"Rows: {len(df)}")
        print(f"Columns: {len(df.columns)}")
        print(df.head(2).to_string(index=False))
