"""Download the Coffee Board PDF and save local and ICO prices to MySQL."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from database import get_db_connection  # noqa: E402
from services.coffee_board_pdf import fetch_market_prices  # noqa: E402
from services.monthly_market_csv import (  # noqa: E402
    rebuild_monthly_local_training_csv,
    rebuild_monthly_market_csv,
)


def import_market_prices():
    observations = fetch_market_prices()
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.executemany(
            """INSERT INTO coffee_market_prices
                   (market_type, coffee_type, product_form, price_low, price_high,
                    unit, source, recorded_at, report_date)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE
                   price_low=VALUES(price_low),
                   price_high=VALUES(price_high),
                   unit=VALUES(unit),
                   source=VALUES(source),
                   recorded_at=VALUES(recorded_at)""",
            observations,
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    local_rows = [row for row in observations if row[0] == "KARNATAKA_RAW"]
    ico_rows = [row for row in observations if row[0] == "ICO_INDICATOR"]
    print(f"Karnataka report date: {local_rows[0][8]} (price date in PDF: {local_rows[0][7]})")
    for _, coffee_type, product_form, low, high, _, _, _, _ in local_rows:
        print(
            f"{coffee_type} {product_form}: INR {low}/kg - INR {high}/kg "
            f"(INR {low * 50} / INR {high * 50} per 50 kg bag)"
        )
    print(f"ICO report date: {ico_rows[0][8]} (indicator date in PDF: {ico_rows[0][7]})")
    for _, coffee_type, _, low, _, _, _, _, _ in ico_rows:
        print(f"ICO {coffee_type}: INR {low}/kg")
    print(f"Imported or refreshed {len(observations)} Coffee Board price records.")
    snapshots = rebuild_monthly_market_csv()
    print(f"Monthly CSV refreshed: {snapshots} category/month snapshots.")
    training_rows = rebuild_monthly_local_training_csv()
    print(f"Monthly local training CSV refreshed: {training_rows} category/month rows.")


if __name__ == "__main__":
    import_market_prices()
