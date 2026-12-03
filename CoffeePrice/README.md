# CoffeePrice – Flask + MySQL

CoffeePrice is a VTU mini-project starter for a coffee market dashboard aimed at growers in Karnataka. The frontend design is based on the uploaded CoffeePrice mockup: espresso/coffee-brown colors, cream background, Playfair Display + Poppins typography, animated cards, calculator and trend section.

## Run locally (Windows)

1. Extract the ZIP and open the folder in VS Code.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install packages:
   ```powershell
   pip install -r requirements.txt
   ```
4. In MySQL Workbench, run `database/schema.sql`.
5. Copy `.env.example` to `.env` and enter your MySQL password.
6. Start the app:
   ```powershell
   python app.py
   ```
7. Visit `http://127.0.0.1:5000`.

## What's included
- Responsive CoffeePrice dashboard using the uploaded visual direction
- Arabica and Robusta latest-price cards
- Market cards, charts and price history can switch between INR per kg and INR per 50 kg bag; database records remain per kg
- Coffee value calculator for whole 50 kg bags
- 7-day / 30-day price trend chart
- 5-year and MAX history chart ranges for the supplied monthly Arabica and Robusta CSV records
- Basic rule-based trend message based on recorded history
- Starter Kannada toggle for the dashboard intro
- Public, no-account Flask + MySQL dashboard and price history API
- PDF text extraction and international API integration placeholders

## Important
- Sample SQL prices are marked DEMO ONLY and are not real market prices.
- Live API integration is not connected because a reliable data provider has not yet been selected.
- PDF extraction currently extracts text; parsing Coffee Board report tables requires testing against the actual PDF layout and manual verification.
- CSV history is monthly from January 1992 through September 2026 and is labeled as provided historical data. It is not a live quote feed; the 7-day and 30-day charts need recent price records.
- The farmer-facing app has no login, registration, or public price-edit endpoint. Historical records are loaded through the local CSV importer.
- The trend message is a simple historical rule, not a guaranteed sell-price prediction.
- The Arabica-vs-Robusta comparison table has been left out of scope.

## Import supplied historical CSV files

The files in `data/history/` contain monthly observations in INR/kg. After configuring `.env` and creating the `coffee_prices` table, run this from the `CoffeePrice` folder:

```powershell
python scripts/import_price_history.py
```

The importer validates the dates and prices, labels each row with its CSV filename, and skips dates it has already imported so it can be run again safely.
