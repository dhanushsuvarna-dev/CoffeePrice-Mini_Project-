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
            SELECT p.market_type, p.coffee_type, p.product_form,
                   p.price_low, p.price_high, p.unit, p.source,
                   p.recorded_at, p.report_date
            FROM coffee_market_prices AS p
            WHERE p.report_date = (
                SELECT MAX(p2.report_date)
                FROM coffee_market_prices AS p2
                WHERE p2.market_type = p.market_type
                  AND p2.coffee_type = p.coffee_type
                  AND p2.product_form = p.product_form
            )
            ORDER BY p.market_type, p.coffee_type, p.product_form
        """)
        market_prices = cursor.fetchall()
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
    app.run(debug=True)
