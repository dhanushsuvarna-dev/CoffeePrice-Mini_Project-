"""Backfill Coffee Board archive reports in resumable month-sized batches."""

import argparse
from datetime import date, datetime, timedelta
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from database import get_db_connection  # noqa: E402
from services.coffee_board_pdf import PDF_ARCHIVE_DIR, fetch_archived_market_prices  # noqa: E402
from services.monthly_market_csv import (  # noqa: E402
    rebuild_monthly_local_training_csv,
    rebuild_monthly_market_csv,
)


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
        description="Import available Coffee Board PDFs and build monthly local-price averages."
    )
    parser.add_argument(
        "--days",
        type=int,
        help="Recent calendar days to include (1-90). Defaults to the last 30 days.",
    )
    parser.add_argument("--start-date", help="Inclusive start date, YYYY-MM-DD (use with --end-date).")
    parser.add_argument("--end-date", help="Inclusive end date, YYYY-MM-DD (use with --start-date).")
    args = parser.parse_args()
    if bool(args.start_date) != bool(args.end_date):
        parser.error("--start-date and --end-date must be supplied together.")
    if args.days is not None and args.start_date:
        parser.error("Use either --days or a --start-date/--end-date range, not both.")

    try:
        if args.start_date:
            start_date = datetime.strptime(args.start_date, "%Y-%m-%d").date()
            end_date = datetime.strptime(args.end_date, "%Y-%m-%d").date()
            if start_date > end_date:
                parser.error("--start-date must be on or before --end-date.")
        else:
            days = args.days if args.days is not None else 30
            if not 1 <= days <= 90:
                parser.error("--days must be between 1 and 90.")
            end_date = date.today()
            start_date = end_date - timedelta(days=days - 1)
    except ValueError:
        parser.error("Dates must use YYYY-MM-DD format.")

    total_reports = 0
    total_rows = 0
    total_issues = []
    first_batch = True
    for batch_start, batch_end in _month_batches(start_date, end_date):
        observations, report_dates, issues = fetch_archived_market_prices(
            batch_start,
            batch_end,
            pdf_archive_dir=PDF_ARCHIVE_DIR,
        )
        total_issues.extend(issues)
        if observations:
            # Only the requested range's first batch receives the legacy-date
            # cleanup buffer; later batches must not delete earlier imports.
            cleanup_start = batch_start - timedelta(days=7) if first_batch else batch_start
            save_observations(observations, cleanup_start, batch_end)
            total_reports += len(report_dates)
            total_rows += len(observations)
            print(f"{batch_start:%Y-%m}: refreshed {len(report_dates)} reports, {len(observations)} rows.")
        elif issues:
            print(f"{batch_start:%Y-%m}: no reports imported; see archive issues below.")
        else:
            print(
                f"{batch_start:%Y-%m}: no report was published in the requested "
                "dates (weekends/holidays may have no report)."
            )

        # Commit each month to SQL and rebuild outputs so an interrupted
        # multi-year run can safely resume without losing completed months.
        rebuild_monthly_market_csv()
        rebuild_monthly_local_training_csv()
        first_batch = False

    print(f"Archive window: {start_date} through {end_date}")
    print(f"Reports imported or refreshed: {total_reports}")
    print(f"Market-price rows imported or refreshed: {total_rows}")
    print(f"PDF archive folder: {PDF_ARCHIVE_DIR}")
    print(f"Monthly local training CSV: {PROJECT_ROOT / 'data' / 'history' / 'coffee_board_monthly_training.csv'}")
    if total_issues:
        print(f"Archive entries not imported: {len(total_issues)}")
        for issue in total_issues:
            print(f"- {issue}")
    print(
        "Only dates listed as reports in the Coffee Board archive are processed. "
        "Unlisted dates, including weekends and holidays, are normal and are skipped."
    )


def _month_batches(start_date, end_date):
    """Yield inclusive date ranges limited to one calendar month each."""
    current = start_date
    while current <= end_date:
        if current.month == 12:
            next_month = date(current.year + 1, 1, 1)
        else:
            next_month = date(current.year, current.month + 1, 1)
        batch_end = min(end_date, next_month - timedelta(days=1))
        yield current, batch_end
        current = next_month


if __name__ == "__main__":
    main()
