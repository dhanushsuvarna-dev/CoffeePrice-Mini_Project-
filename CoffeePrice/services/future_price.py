"""Short-horizon Karnataka Coffee Board price outlook and sell/hold suggestion."""

from bisect import bisect_left
from datetime import date, timedelta

from database import get_db_connection


HISTORY_WINDOW = 30
BACKTEST_CALENDAR_DAYS = 365
BACKTEST_STEP_REPORTS = 5
FORECAST_DAYS = 7


def _median_report_gap(history):
    gaps = sorted((right[0] - left[0]).days for left, right in zip(history, history[1:]))
    return max(1.0, gaps[len(gaps) // 2]) if gaps else 1.0


def _fit_holt_damped(history, alpha=0.35, beta=0.15, damping=0.9):
    """Fit damped Holt level/trend states to irregularly dated report prices."""
    history = history[-HISTORY_WINDOW:]
    if len(history) < 2:
        return history[-1][1] if history else 0.0, 0.0
    level = float(history[1][1])
    gap = max(1, (history[1][0] - history[0][0]).days)
    trend = (float(history[1][1]) - float(history[0][1])) / gap
    for (previous_day, _), (day, observed) in zip(history[1:-1], history[2:]):
        steps = max(1, (day - previous_day).days)
        decay = damping ** steps
        prior_level = level + trend * sum(damping ** index for index in range(1, steps + 1))
        next_level = alpha * float(observed) + (1 - alpha) * prior_level
        trend = beta * ((next_level - level) / steps) + (1 - beta) * decay * trend
        level = next_level
    return level, trend


def _holt_forecast(history, horizon_days):
    level, trend_per_day = _fit_holt_damped(history)
    damping = 0.9
    trend_sum = sum(damping ** day for day in range(1, horizon_days + 1))
    return max(0.01, level + trend_per_day * trend_sum)


def _backtest_mae(history):
    """Measure 7-calendar-day forecasts at weekly rolling origins over one year."""
    if len(history) < HISTORY_WINDOW + 12:
        raise ValueError("At least 42 daily Coffee Board reports are required for a 7-day backtest.")
    dates = [day for day, _ in history]
    cutoff = history[-1][0] - timedelta(days=BACKTEST_CALENDAR_DAYS)
    first_index = max(HISTORY_WINDOW - 1, bisect_left(dates, cutoff))
    errors = []
    for index in range(first_index, len(history) - 1, BACKTEST_STEP_REPORTS):
        target_day = history[index][0] + timedelta(days=FORECAST_DAYS)
        target_index = bisect_left(dates, target_day, lo=index + 1)
        if target_index >= len(history):
            continue
        # If a long holiday gap leaves no nearby report, don't score that origin.
        if (dates[target_index] - target_day).days > 3:
            continue
        prediction = _holt_forecast(history[:index + 1], FORECAST_DAYS)
        errors.append(abs(history[target_index][1] - prediction))
    if len(errors) < 8:
        raise ValueError("Not enough recent report dates to evaluate the 7-day forecast reliably.")
    return sum(errors) / len(errors), len(errors)


def get_future_price_forecast(coffee_type, product_form, today=None):
    """Return a Holt damped-trend 7-day outlook and cautious daily signal."""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """SELECT report_date, AVG((price_low + price_high) / 2) AS midpoint
               FROM coffee_market_prices
               WHERE market_type = 'KARNATAKA_RAW'
                 AND coffee_type = %s AND product_form = %s
               GROUP BY report_date
               ORDER BY report_date""",
            (coffee_type, product_form),
        )
        rows = cursor.fetchall()
    finally:
        cursor.close()
        connection.close()

    history = [(row["report_date"], float(row["midpoint"])) for row in rows]
    if len(history) < HISTORY_WINDOW + 12:
        raise ValueError(
            f"At least {HISTORY_WINDOW + 12} daily reports are required; "
            f"only {len(history)} are available."
        )

    as_of = today or date.today()
    latest_report_date, latest_midpoint = history[-1]
    fitted_level, fitted_trend_per_day = _fit_holt_damped(history)
    typical_error, backtest_origins = _backtest_mae(history)
    # A decline must exceed the observed 7-day backtest error before we emit SELL.
    sell_threshold = max(typical_error, latest_midpoint * 0.005)
    forecast = []
    chart = [{"date": as_of.isoformat(), "price_per_kg": round(latest_midpoint, 2), "kind": "current"}]
    for day_offset in range(1, FORECAST_DAYS + 1):
        forecast_date = as_of + timedelta(days=day_offset)
        horizon = (forecast_date - latest_report_date).days
        damping = 0.9
        trend_sum = sum(damping ** step for step in range(1, horizon + 1))
        predicted = max(0.01, fitted_level + fitted_trend_per_day * trend_sum)
        action = "SELL" if predicted <= latest_midpoint - sell_threshold else "HOLD"
        item = {
            "date": forecast_date.isoformat(),
            "price_per_kg": round(predicted, 2),
            "change_from_current_percent": round((predicted - latest_midpoint) / latest_midpoint * 100, 2),
            "recommendation": action,
        }
        forecast.append(item)
        chart.append({"date": item["date"], "price_per_kg": item["price_per_kg"], "kind": "forecast"})

    return {
        "coffee_type": coffee_type,
        "product_form": product_form,
        "method": "Holt damped trend on Karnataka Coffee Board report prices",
        "as_of_date": as_of.isoformat(),
        "latest_report_date": latest_report_date.isoformat(),
        "latest_midpoint_inr_per_kg": round(latest_midpoint, 2),
        "history_reports": len(history),
        "model_reports": min(HISTORY_WINDOW, len(history)),
        "forecast_days": FORECAST_DAYS,
        "backtest_origins": backtest_origins,
        "backtest_mae_inr_per_kg": round(typical_error, 2),
        "sell_threshold_inr_per_kg": round(sell_threshold, 2),
        "chart": chart,
        "forecast": forecast,
        "disclaimer": "Trend-based suggestion only. Actual prices and buyer offers may differ.",
    }
