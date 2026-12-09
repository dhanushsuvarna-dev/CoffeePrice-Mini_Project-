from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from config import Config
from database import get_db_connection
from routes.prices import prices_bp

app = Flask(__name__)
app.config.from_object(Config)

app.register_blueprint(prices_bp)

@app.route("/")
def home():
    local_market_prices = []
    ico_prices = []
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT market_type, coffee_type, product_form, price_low, price_high,
                   unit, source, recorded_at, report_date, report_rank
            FROM (
                SELECT p.market_type, p.coffee_type, p.product_form,
                       p.price_low, p.price_high, p.unit, p.source,
                       p.recorded_at, p.report_date,
                       ROW_NUMBER() OVER (
                           PARTITION BY p.market_type, p.coffee_type, p.product_form
                           ORDER BY p.report_date DESC
                       ) AS report_rank
                FROM coffee_market_prices AS p
            ) AS ranked_prices
            WHERE report_rank <= 2
            ORDER BY market_type, coffee_type, product_form, report_rank
        """)
        recent_rows = cursor.fetchall()
        latest_by_product = {}
        previous_by_product = {}
        for row in recent_rows:
            key = (row["market_type"], row["coffee_type"], row["product_form"])
            if key not in latest_by_product:
                latest_by_product[key] = row
            else:
                previous_by_product[key] = row

        market_prices = []
        for key, current in latest_by_product.items():
            previous = previous_by_product.get(key)
            current["change_low_per_kg"] = (
                current["price_low"] - previous["price_low"] if previous else None
            )
            current["change_high_per_kg"] = (
                current["price_high"] - previous["price_high"] if previous else None
            )
            market_prices.append(current)
        local_market_prices = [
            row for row in market_prices if row["market_type"] == "KARNATAKA_RAW"
        ]
        ico_prices = [
            row for row in market_prices if row["market_type"] == "ICO_INDICATOR"
        ]
    except Exception as exc:
        app.logger.error("Could not load market prices: %s", exc)
        flash("Market price data is not available. Check MySQL and apply the market-price SQL setup.", "warning")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    return render_template(
        "index.html",
        local_market_prices=local_market_prices,
        ico_prices=ico_prices,
    )

@app.route("/health")
def health():
    try:
        conn = get_db_connection()
        conn.close()
        return jsonify(status="ok", database="connected")
    except Exception as exc:
        return jsonify(status="error", database="disconnected", detail=str(exc)), 500

if __name__ == "__main__":
       app.run(host="0.0.0.0", port=5000, debug=True)

    
