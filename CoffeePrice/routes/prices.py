from flask import Blueprint, render_template, request, jsonify
from database import get_db_connection

prices_bp = Blueprint("prices", __name__)

@prices_bp.route("/dashboard")
def dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT coffee_type, price, unit, source, recorded_at
        FROM coffee_prices
        ORDER BY recorded_at DESC LIMIT 20
    """)
    prices = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("dashboard.html", prices=prices)

@prices_bp.route("/api/prices")
def price_history():
    coffee_type = request.args.get("type", "Arabica")
    if coffee_type not in ("Arabica", "Robusta"):
        return jsonify(error="Unsupported coffee type."), 400

    period = request.args.get("days", "7").lower()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if period == "all":
        cursor.execute("""
            SELECT DATE(recorded_at) AS date, AVG(price) AS price
            FROM coffee_prices
            WHERE coffee_type=%s AND source NOT LIKE 'DEMO ONLY%%'
            GROUP BY DATE(recorded_at)
            ORDER BY date
        """, (coffee_type,))
    elif period == "5y":
        cursor.execute("""
            SELECT DATE(recorded_at) AS date, AVG(price) AS price
            FROM coffee_prices
            WHERE coffee_type=%s AND source NOT LIKE 'DEMO ONLY%%'
              AND recorded_at >= DATE_SUB(NOW(), INTERVAL 5 YEAR)
            GROUP BY DATE(recorded_at)
            ORDER BY date
        """, (coffee_type,))
    else:
        try:
            days = min(max(int(period), 1), 3650)
        except ValueError:
            cursor.close()
            conn.close()
            return jsonify(error="Days must be a number or 'all'."), 400
        cursor.execute("""
            SELECT DATE(recorded_at) AS date, AVG(price) AS price
            FROM coffee_prices
            WHERE coffee_type=%s AND source NOT LIKE 'DEMO ONLY%%'
              AND recorded_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
            GROUP BY DATE(recorded_at)
            ORDER BY date
        """, (coffee_type, days))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify([{"date": row["date"].isoformat(), "price": float(row["price"])} for row in rows])

