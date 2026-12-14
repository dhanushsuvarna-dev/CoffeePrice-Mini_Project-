import csv
from datetime import date, datetime
from pathlib import Path

from flask import Blueprint, current_app, request, jsonify
from database import get_db_connection
from services.monthly_market_csv import OUTPUT_PATH as MONTHLY_MARKET_CSV

prices_bp = Blueprint("prices", __name__)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
HISTORY_DIR = PROJECT_ROOT / "data" / "history"


def _years_ago(day, years):
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return day.replace(year=day.year - years, day=28)


def _five_years_ago(day):
    return _years_ago(day, 5)


def _read_monthly_history_csv(coffee_type, period):
    path = HISTORY_DIR / f"{coffee_type}_INR_KG.csv"
    start_date = _five_years_ago(date.today()) if period == "5y" else None
    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            observation_date = datetime.strptime(row["observation_date"], "%d-%m-%Y").date()
            if start_date is None or observation_date >= start_date:
                rows.append({
                    "date": observation_date.isoformat(),
                    "price": float(row["Price_INR_KG"]),
                })
    return jsonify(rows)


def _read_monthly_market_csv(market_type, coffee_type, product_form, period):
    start_date = _five_years_ago(date.today()) if period == "5y" else None
    rows = []
    with MONTHLY_MARKET_CSV.open("r", encoding="utf-8-sig", newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            if (
                row["market_type"] != market_type
                or row["coffee_type"] != coffee_type
                or row["product_form"] != product_form
            ):
                continue
            month_start = date.fromisoformat(row["month_start"])
            if start_date is not None and month_start < start_date:
                continue
            rows.append({
                "date": month_start.isoformat(),
                "report_date": row["report_date"],
                "quote_date": row["quote_date"],
                "low": float(row["price_low_inr_per_kg"]),
                "high": float(row["price_high_inr_per_kg"]),
            })
    return jsonify(rows)

@prices_bp.route("/api/prices")
def price_history():
    coffee_type = request.args.get("type", "Arabica")
    if coffee_type not in ("Arabica", "Robusta"):
        return jsonify(error="Unsupported coffee type."), 400

    period = request.args.get("days", "7").lower()
    if period in ("5y", "all"):
        try:
            return _read_monthly_history_csv(coffee_type, period)
        except (OSError, KeyError, ValueError) as exc:
            current_app.logger.error("Could not read %s history CSV: %s", coffee_type, type(exc).__name__)
            return jsonify(error=f"Could not read the {coffee_type} history data."), 500

    try:
        days = min(max(int(period), 1), 3650)
    except ValueError:
        return jsonify(error="Days must be a number, '5y', or 'all'."), 400
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT DATE(recorded_at) AS date, AVG(price) AS price
            FROM coffee_prices
            WHERE coffee_type=%s AND source NOT LIKE 'DEMO ONLY%%'
              AND recorded_at >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
            GROUP BY DATE(recorded_at)
            ORDER BY date
        """, (coffee_type, days - 1))
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()
    return jsonify([{"date": row["date"].isoformat(), "price": float(row["price"])} for row in rows])


@prices_bp.route("/api/market-prices")
def market_price_history():
    market_type = request.args.get("market", "KARNATAKA_RAW")
    coffee_type = request.args.get("type", "Arabica")
    product_form = request.args.get("form", "Parchment")
    period = request.args.get("days", "30").lower()

    if market_type not in ("KARNATAKA_RAW", "ICO_INDICATOR"):
        return jsonify(error="Unsupported market data source."), 400
    if coffee_type not in ("Arabica", "Robusta"):
        return jsonify(error="Unsupported coffee type."), 400
    if market_type == "KARNATAKA_RAW" and product_form not in ("Parchment", "Cherry"):
        return jsonify(error="Unsupported Karnataka coffee form."), 400
    if market_type == "ICO_INDICATOR":
        product_form = "International indicator"

    if period in ("5y", "all") and market_type == "ICO_INDICATOR":
        try:
            return _read_monthly_market_csv(market_type, coffee_type, product_form, period)
        except (OSError, KeyError, ValueError) as exc:
            current_app.logger.error("Could not read Coffee Board monthly CSV: %s", type(exc).__name__)
            return jsonify(error="Could not read the monthly Coffee Board history data."), 500

    params = [market_type, coffee_type, product_form]
    if period in ("1y", "2y", "5y", "all") and market_type == "KARNATAKA_RAW":
        date_filter = ""
        if period != "all":
            date_filter = "AND report_date >= %s"
            params.append(_years_ago(date.today(), int(period[:-1])))
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                f"""SELECT report_date AS date, price_low, price_high
                    FROM coffee_market_prices
                    WHERE market_type=%s AND coffee_type=%s AND product_form=%s
                    {date_filter}
                    ORDER BY report_date""",
                tuple(params),
            )
            rows = cursor.fetchall()
        finally:
            cursor.close()
            connection.close()
        return jsonify([
            {"date": row["date"].isoformat(), "low": float(row["price_low"]), "high": float(row["price_high"])}
            for row in rows
        ])

    try:
        days = min(max(int(period), 1), 3650)
    except ValueError:
        return jsonify(error="Days must be a number, '5y', or 'all'."), 400
    if days == 7:
        date_filter = ""
        order_limit = "ORDER BY report_date DESC LIMIT 7"
    else:
        date_filter = "AND report_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)"
        params.append(days - 1)
        order_limit = "ORDER BY report_date"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            f"""SELECT report_date AS date, price_low, price_high
                FROM coffee_market_prices
                WHERE market_type=%s AND coffee_type=%s AND product_form=%s
                {date_filter}
                {order_limit}""",
            tuple(params),
        )
        rows = cursor.fetchall()
        if days == 7:
            rows.reverse()
    finally:
        cursor.close()
        connection.close()

    return jsonify([
        {
            "date": row["date"].isoformat(),
            "low": float(row["price_low"]),
            "high": float(row["price_high"]),
        }
        for row in rows
    ])

