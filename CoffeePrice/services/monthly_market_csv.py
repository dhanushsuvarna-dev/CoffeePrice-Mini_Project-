"""Rebuild monthly Coffee Board snapshots from the dated MySQL market records."""

import csv
from datetime import date
import os
from pathlib import Path

from database import get_db_connection


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = PROJECT_ROOT / "data" / "history" / "coffee_board_monthly.csv"
CSV_FIELDS = (
    "month_start",
    "report_date",
    "quote_date",
    "market_type",
    "coffee_type",
    "product_form",
    "price_low_inr_per_kg",
    "price_high_inr_per_kg",
    "source",
)


def rebuild_monthly_market_csv():
    """Write the first report in each month/category as a dated snapshot."""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT p.market_type, p.coffee_type, p.product_form,
                   p.price_low, p.price_high, p.source,
                   p.recorded_at AS quote_date, p.report_date
            FROM coffee_market_prices AS p
            JOIN (
                SELECT market_type, coffee_type, product_form,
                       YEAR(report_date) AS quote_year,
                       MONTH(report_date) AS quote_month,
                       MIN(report_date) AS first_report_date
                FROM coffee_market_prices
                GROUP BY market_type, coffee_type, product_form,
                         YEAR(report_date), MONTH(report_date)
            ) AS first_quotes
              ON p.market_type = first_quotes.market_type
             AND p.coffee_type = first_quotes.coffee_type
             AND p.product_form = first_quotes.product_form
             AND YEAR(p.report_date) = first_quotes.quote_year
             AND MONTH(p.report_date) = first_quotes.quote_month
             AND p.report_date = first_quotes.first_report_date
            ORDER BY p.report_date, p.market_type, p.coffee_type, p.product_form
        """)
        observations = cursor.fetchall()
    finally:
        cursor.close()
        connection.close()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = OUTPUT_PATH.with_suffix(".csv.tmp")
    with temp_path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in observations:
            report_date = row["report_date"]
            writer.writerow({
                "month_start": date(report_date.year, report_date.month, 1).isoformat(),
                "report_date": report_date.isoformat(),
                "quote_date": row["quote_date"].isoformat(),
                "market_type": row["market_type"],
                "coffee_type": row["coffee_type"],
                "product_form": row["product_form"],
                "price_low_inr_per_kg": row["price_low"],
                "price_high_inr_per_kg": row["price_high"],
                "source": row["source"],
            })
    os.replace(temp_path, OUTPUT_PATH)
    return len(observations)
