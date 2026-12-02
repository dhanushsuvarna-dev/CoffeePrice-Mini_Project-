"""Import the supplied monthly Arabica and Robusta CSV history into MySQL."""

import csv
import sys
from datetime import datetime, time
from decimal import Decimal, InvalidOperation
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from database import get_db_connection  # noqa: E402


DATASETS = (
    ("Arabica", "Arabica_INR_KG.csv"),
    ("Robusta", "Robusta_INR_KG.csv"),
)
DATE_COLUMN = "observation_date"
PRICE_COLUMN = "Price_INR_KG"


def read_dataset(coffee_type, filename):
    path = PROJECT_ROOT / "data" / "history" / filename
    if not path.is_file():
        raise FileNotFoundError(f"Missing historical data file: {path}")

    observations = []
    seen_dates = set()
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if not reader.fieldnames or not {DATE_COLUMN, PRICE_COLUMN}.issubset(reader.fieldnames):
            raise ValueError(f"{filename} must contain {DATE_COLUMN} and {PRICE_COLUMN} columns.")

        for line_number, row in enumerate(reader, start=2):
            try:
                observation_date = datetime.strptime(row[DATE_COLUMN].strip(), "%d-%m-%Y").date()
                price = Decimal(row[PRICE_COLUMN].strip())
            except (AttributeError, ValueError, InvalidOperation) as exc:
                raise ValueError(f"Invalid date or price in {filename}, row {line_number}.") from exc

            if not price.is_finite() or price <= 0:
                raise ValueError(f"Price must be positive in {filename}, row {line_number}.")
            if observation_date in seen_dates:
                raise ValueError(f"Duplicate date in {filename}, row {line_number}.")

            seen_dates.add(observation_date)
            observations.append((observation_date, price))

    if not observations:
        raise ValueError(f"No observations found in {filename}.")
    return coffee_type, filename, observations


def import_history():
    datasets = [read_dataset(coffee_type, filename) for coffee_type, filename in DATASETS]
    connection = get_db_connection()
    cursor = connection.cursor()
    imported = 0
    skipped = 0

    try:
        for coffee_type, filename, observations in datasets:
            source = f"Provided CSV history: {filename}"
            cursor.execute(
                "SELECT DATE(recorded_at) FROM coffee_prices WHERE coffee_type=%s AND source=%s",
                (coffee_type, source),
            )
            existing_dates = {row[0] for row in cursor.fetchall()}
            rows_to_insert = []

            for observation_date, price in observations:
                if observation_date in existing_dates:
                    skipped += 1
                    continue
                recorded_at = datetime.combine(observation_date, time.min)
                rows_to_insert.append(
                    (coffee_type, price, "INR/kg", source, recorded_at)
                )

            if rows_to_insert:
                cursor.executemany(
                    """
                    INSERT INTO coffee_prices
                        (coffee_type, price, unit, source, recorded_at)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    rows_to_insert,
                )
                imported += len(rows_to_insert)

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    print(f"Historical import complete: {imported} inserted, {skipped} already present.")


if __name__ == "__main__":
    import_history()
