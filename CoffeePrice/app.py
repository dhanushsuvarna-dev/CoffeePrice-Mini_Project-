from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from config import Config
from database import get_db_connection
from routes.prices import prices_bp

app = Flask(__name__)
app.config.from_object(Config)

app.register_blueprint(prices_bp)

@app.route("/")
def home():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT p.coffee_type, p.price, p.unit, p.source, p.recorded_at
            FROM coffee_prices AS p
            WHERE p.id = (
                SELECT p2.id
                FROM coffee_prices AS p2
                WHERE p2.coffee_type = p.coffee_type
                ORDER BY p2.recorded_at DESC, p2.id DESC
                LIMIT 1
            )
            ORDER BY p.coffee_type
        """)
        latest_prices = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as exc:
        app.logger.error("Could not load prices: %s", exc)
        latest_prices = []
        flash("Database is not connected yet. Check your .env settings and MySQL server.", "warning")
    return render_template("index.html", latest_prices=latest_prices)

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
