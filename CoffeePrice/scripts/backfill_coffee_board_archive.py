"""Backfill available Coffee Board market reports for the last N calendar days."""

import argparse
from datetime import date, timedelta
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from database import get_db_connection  # noqa: E402
from services.coffee_board_pdf import fetch_archived_market_prices  # noqa: E402
from services.monthly_market_csv import rebuild_monthly_market_csv  # noqa: E402


def save_observations(observations, legacy_start_date, report_end_date):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        # Remove pre-migration rows whose report date was only guessed from
        # the embedded price date. The archive rows below replace them with
        # the actual publication date; keep the cleanup bounded to this run.
        cursor.execute(
            """DELETE FROM coffee_market_prices
               WHERE report_date = recorded_at
                 AND report_date BETWEEN %s AND %s""",
            (legacy_start_date, report_end_date),
        )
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


def main():
    parser = argparse.ArgumentParser(
        description="Import available Coffee Board PDFs for a recent date range."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Calendar days to include, including today (default: 30; maximum: 90).",
    )
    args = parser.parse_args()
    if not 1 <= args.days <= 90:
        parser.error("--days must be between 1 and 90.")

    end_date = date.today()
    start_date = end_date - timedelta(days=args.days - 1)
    observations, report_dates, issues = fetch_archived_market_prices(start_date, end_date)
    if not observations:
        raise RuntimeError("No Coffee Board reports were successfully parsed; nothing was saved.")

    save_observations(observations, start_date - timedelta(days=7), end_date)
    snapshot_count = rebuild_monthly_market_csv()
    print(f"Archive window: {start_date} through {end_date} ({args.days} calendar days)")
    print(f"Reports imported or refreshed: {len(report_dates)}")
    print(f"Market-price rows imported or refreshed: {len(observations)}")
    print(f"Monthly CSV refreshed: {snapshot_count} category/month snapshots.")
    if report_dates:
        print("Report dates: " + ", ".join(day.isoformat() for day in report_dates))
    if issues:
        print(f"Archive entries not imported: {len(issues)}")
        for issue in issues:
            print(f"- {issue}")
    print("Dates without a report are skipped; these can include weekends and holidays.")


if __name__ == "__main__":
    main()
