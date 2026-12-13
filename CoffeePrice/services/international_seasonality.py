"""Pure-Python monthly international seasonal outlook from INR/kg CSV history."""

import csv
from datetime import date
from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
HISTORY_DIR = PROJECT_ROOT / "data" / "history"
FORECAST_HORIZON = 12
MINIMUM_HISTORY_MONTHS = 12 * 10
SEASONAL_WEIGHT = 0.5
TREND_WEIGHT = 0.5
TREND_DAMPING = 0.85


def _read_series(coffee_type):
    path = HISTORY_DIR / f"{coffee_type}_INR_KG.csv"
    observations = []
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            month = date.fromisoformat(
                f"{row['observation_date'][6:10]}-{row['observation_date'][3:5]}-01"
            )
            observations.append((month, float(row["Price_INR_KG"])))
    observations.sort()
    if len(observations) < MINIMUM_HISTORY_MONTHS:
        raise ValueError("At least ten years of international monthly prices are required.")
    return observations


def _historical_monthly_changes(observations):
    changes_by_month = {month: [] for month in range(1, 13)}
    all_changes = []
    for (previous_date, previous_price), (current_date, current_price) in zip(observations, observations[1:]):
        month_gap = (current_date.year - previous_date.year) * 12 + current_date.month - previous_date.month
        if month_gap == 1 and previous_price > 0:
            change = current_price / previous_price - 1
            changes_by_month[current_date.month].append(change)
            all_changes.append(change)
    return changes_by_month, all_changes


def _forecast_seasonal_drift(observations, horizon=FORECAST_HORIZON):
    """Blend calendar-month average changes with a damped recent 12-month trend."""
    changes_by_month, all_changes = _historical_monthly_changes(observations)
    fallback_change = sum(all_changes) / len(all_changes) if all_changes else 0.0
    latest_date, latest_price = observations[-1]
    if len(observations) >= 13:
        year_ago_date, year_ago_price = observations[-13]
        months_between = (latest_date.year - year_ago_date.year) * 12 + latest_date.month - year_ago_date.month
        if months_between == 12 and year_ago_price > 0:
            recent_monthly_trend = (latest_price / year_ago_price) ** (1 / 12) - 1
        else:
            recent_monthly_trend = fallback_change
    else:
        recent_monthly_trend = fallback_change

    forecast = []
    previous_forecast = latest_price
    for step in range(1, horizon + 1):
        month_number = latest_date.month + step
        year = latest_date.year + (month_number - 1) // 12
        month_number = (month_number - 1) % 12 + 1
        month_changes = changes_by_month[month_number]
        seasonal_change = sum(month_changes) / len(month_changes) if month_changes else fallback_change
        damped_trend = recent_monthly_trend * (TREND_DAMPING ** (step - 1))
        change = SEASONAL_WEIGHT * seasonal_change + TREND_WEIGHT * damped_trend
        # Keep the simple percentage model from generating a negative price.
        estimate = max(0.01, previous_forecast * max(0.05, 1 + change))
        forecast.append({
            "month": f"{year:04d}-{month_number:02d}-01",
            "price_inr_per_kg": round(estimate, 2),
        })
        previous_forecast = estimate
    return forecast


def _backtest(observations):
    """Compare 12-month seasonal-trend outlooks with a seasonal-naive baseline."""
    values = [price for _, price in observations]
    first_origin = max(12 * 20, len(values) - 12 * 6)
    model_errors = []
    seasonal_naive_errors = []
    for origin in range(first_origin, len(values) - FORECAST_HORIZON + 1, 12):
        predicted = _forecast_seasonal_drift(observations[:origin])
        actual = values[origin:origin + FORECAST_HORIZON]
        seasonal_naive = values[origin - 12:origin]
        model_errors.extend(
            abs(actual_price - estimate["price_inr_per_kg"])
            for actual_price, estimate in zip(actual, predicted)
        )
        seasonal_naive_errors.extend(
            abs(actual_price - estimate)
            for actual_price, estimate in zip(actual, seasonal_naive)
        )
    if not model_errors:
        return None, None, 0
    return (
        sum(model_errors) / len(model_errors),
        sum(seasonal_naive_errors) / len(seasonal_naive_errors),
        len(model_errors) // FORECAST_HORIZON,
    )


@lru_cache(maxsize=2)
def get_international_seasonal_outlook(coffee_type):
    """Return a 12-month seasonal-drift outlook and calendar-month history."""
    if coffee_type not in ("Arabica", "Robusta"):
        raise ValueError("Unsupported coffee type.")
    observations = _read_series(coffee_type)
    changes_by_month, _ = _historical_monthly_changes(observations)
    mae, seasonal_mae, origins = _backtest(observations)
    latest_month = observations[-1][0]
    current_month = date.today().replace(day=1)
    months_behind = max(
        0,
        (current_month.year - latest_month.year) * 12 + current_month.month - latest_month.month,
    )
    # Forecast through the present month, then show the next 12 future months.
    all_forecasts = _forecast_seasonal_drift(observations, max(FORECAST_HORIZON, months_behind + FORECAST_HORIZON))
    forecast = [
        item for item in all_forecasts
        if date.fromisoformat(item["month"]) > current_month
    ][:FORECAST_HORIZON]

    seasonality = []
    for month, changes in changes_by_month.items():
        seasonality.append({
            "month": month,
            "observations": len(changes),
            "average_change_percent": round(sum(changes) / len(changes) * 100, 2) if changes else None,
            "average_absolute_change_percent": round(
                sum(abs(change) for change in changes) / len(changes) * 100, 2
            ) if changes else None,
            "up_months": sum(change > 0 for change in changes),
            "down_months": sum(change < 0 for change in changes),
        })

    return {
        "coffee_type": coffee_type,
        "model": "Seasonal average monthly change + damped recent trend",
        "history_start": observations[0][0].isoformat(),
        "history_end": observations[-1][0].isoformat(),
        "history_months": len(observations),
        "forecast_horizon_months": FORECAST_HORIZON,
        "months_behind_current": max(0, months_behind - 1),
        "forecast_start": forecast[0]["month"] if forecast else None,
        "forecast_end": forecast[-1]["month"] if forecast else None,
        "backtest_origins": origins,
        "backtest_mae_inr_per_kg": round(mae, 2) if mae is not None else None,
        "seasonal_naive_mae_inr_per_kg": round(seasonal_mae, 2) if seasonal_mae is not None else None,
        "forecast": forecast,
        "seasonality": seasonality,
        "disclaimer": "International historical reference only; it is not a Karnataka farm-gate price forecast.",
    }
