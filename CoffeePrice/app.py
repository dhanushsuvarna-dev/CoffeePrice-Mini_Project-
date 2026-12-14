from flask import Flask, render_template, request, flash, jsonify
from config import Config
from database import get_db_connection
from routes.prices import prices_bp
from services.future_price import get_future_price_forecast
from services.international_seasonality import get_international_seasonal_outlook
from services.gemini_chat import GeminiChatError, generate_chat_answer

app = Flask(__name__)
app.config.from_object(Config)

app.register_blueprint(prices_bp)


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response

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
        app.logger.warning("Health check could not connect to MySQL: %s", type(exc).__name__)
        return jsonify(status="error", database="disconnected"), 500

@app.route("/future-price")
def future_price_page():
    return render_template("future_price.html")

@app.route("/api/chat", methods=["POST"])
def chat_api():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify(error="Request must be a JSON object."), 400
    message = payload.get("message", "")
    language = payload.get("language", "en")
    history = payload.get("history", [])
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Please enter a question."), 400
    if len(message) > 500:
        return jsonify(error="Please keep your question under 500 characters."), 400
    if language not in ("en", "kn"):
        language = "en"
    if not app.config.get("GEMINI_API_KEY"):
        return jsonify(
            error="Gemini API key is not configured.",
            code="gemini_not_configured",
        ), 503
    try:
        answer = generate_chat_answer(message.strip(), language, history)
        return jsonify(answer=answer)
    except GeminiChatError as exc:
        return jsonify(error=str(exc), code=exc.code), 502
    except Exception as exc:
        app.logger.error("Gemini chat request failed: %s", type(exc).__name__)
        return jsonify(
            error="Gemini could not answer just now.",
            code="gemini_unavailable",
        ), 502

@app.route("/api/future-price")
def future_price_api():
    coffee_type = request.args.get("type", "Arabica")
    product_form = request.args.get("form", "Parchment")
    if coffee_type not in ("Arabica", "Robusta"):
        return jsonify(error="Unsupported coffee type."), 400
    if product_form not in ("Parchment", "Cherry"):
        return jsonify(error="Unsupported Karnataka coffee form."), 400
    try:
        return jsonify(get_future_price_forecast(coffee_type, product_form))
    except ValueError as exc:
        return jsonify(error=str(exc)), 422
    except Exception as exc:
        app.logger.error("Could not build 7-day forecast: %s", exc)
        return jsonify(error="Unable to load Coffee Board report history for this forecast."), 500

@app.route("/api/international-seasonality")
def international_seasonality_api():
    coffee_type = request.args.get("type", "Arabica")
    if coffee_type not in ("Arabica", "Robusta"):
        return jsonify(error="Unsupported coffee type."), 400
    try:
        return jsonify(get_international_seasonal_outlook(coffee_type))
    except ValueError as exc:
        return jsonify(error=str(exc)), 422
    except Exception as exc:
        app.logger.error("Could not build international seasonal outlook: %s", exc)
        return jsonify(error="Unable to load the international monthly price outlook."), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=app.config["DEBUG"])

    
