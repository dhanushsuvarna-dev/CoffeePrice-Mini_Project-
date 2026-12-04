"""Download the Coffee Board PDF and save local and ICO prices to MySQL."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from database import get_db_connection  # noqa: E402
from services.coffee_board_pdf import fetch_market_prices  # noqa: E402


def import_market_prices():
    observations = fetch_market_prices()
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.executemany(
            """INSERT INTO coffee_market_prices
                   (market_type, coffee_type, product_form, price_low, price_high,
                    unit, source, recorded_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE
                   price_low=VALUES(price_low),
                   price_high=VALUES(price_high),
                   unit=VALUES(unit),
                   source=VALUES(source)""",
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
    print(f"Karnataka raw coffee quote date: {local_rows[0][7]}")
    for _, coffee_type, product_form, low, high, _, _, _ in local_rows:
        print(
            f"{coffee_type} {product_form}: ₹{low}/kg–₹{high}/kg "
            f"(₹{low * 50}/₹{high * 50} per 50 kg bag)"
        )
    print(f"ICO indicator quote date: {ico_rows[0][7]}")
    for _, coffee_type, _, low, _, _, _, _ in ico_rows:
        print(f"ICO {coffee_type}: ₹{low}/kg")
    print(f"Imported or refreshed {len(observations)} Coffee Board price records.")


if __name__ == "__main__":
    import_market_prices()
