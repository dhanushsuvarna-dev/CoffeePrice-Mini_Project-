"""
Placeholder for an international coffee-price API integration.

Before using a provider, verify its licensing, update frequency, currency,
unit and whether it provides Arabica and Robusta spot/futures prices.
Do not present sample or stale values as live market rates.
"""
import os
import requests

API_URL = os.getenv("COFFEE_PRICE_API_URL", "")
API_KEY = os.getenv("COFFEE_PRICE_API_KEY", "")

def fetch_international_prices():
    if not API_URL:
        raise RuntimeError("Set COFFEE_PRICE_API_URL after selecting a data provider.")
    response = requests.get(
        API_URL,
        headers={"Authorization": f"Bearer {API_KEY}"} if API_KEY else {},
        timeout=15
    )
    response.raise_for_status()
    return response.json()
