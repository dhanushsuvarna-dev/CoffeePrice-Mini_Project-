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
- Coffee Board Karnataka raw coffee ranges for Arabica/Robusta Parchment/Cherry
- Separate Coffee Board ICO Arabica and Robusta international indicator cards
- Market ranges and history can switch between INR per kg and INR per 50 kg bag; market records are stored per kg
- Coffee value calculator for whole 50 kg bags
- 7-day / 30-day price trend chart
- 5-year and MAX history chart ranges for the supplied monthly Arabica and Robusta CSV records
- Basic rule-based trend message based on recorded history
- Starter Kannada toggle for the dashboard intro
- Public, no-account Flask + MySQL dashboard and price history API
- Coffee Board daily PDF download and table extraction

## Important
- Sample SQL prices are marked DEMO ONLY and are not real market prices.
- Coffee Board Karnataka raw prices are state-level reference ranges, not a guaranteed Udupi buyer offer. ICO indicators are international reference prices and appear separately.
- The daily market report is fetched when the importer is run; it is not fetched on every dashboard request. Schedule it daily after confirming the manual import works.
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

## Import Coffee Board daily market prices

For an existing database, first run `database/coffee_market_prices.sql` in MySQL Workbench. A new database gets this table from `database/schema.sql`.

From the `CoffeePrice` folder, run:

```powershell
python scripts/import_coffee_board_pdf.py
```

The script opens the Coffee Board Market Info page, submits its daily-report form, downloads the PDF, and extracts the Karnataka raw-price ranges and ICO INR/kg indicators into the separate `coffee_market_prices` table. Karnataka ranges are converted from INR per 50 kg bag to INR/kg by dividing both endpoints by 50; ICO values are already in INR/kg in the report. The unit selector converts displayed values between per kg and per bag. Re-running the script refreshes the same quote date instead of duplicating it.
