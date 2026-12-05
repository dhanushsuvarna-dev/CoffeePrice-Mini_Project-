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
- 7-day / 30-day chart views automatically show Karnataka raw coffee prices from SQL
- 5-year and MAX chart views automatically show the monthly international historical CSV, labeled separately from Karnataka mandi prices
- Coffee Board monthly snapshot CSV for longer Karnataka raw range and ICO charts
- 5-year and MAX history charts for the supplied monthly Arabica and Robusta CSV records
- Basic rule-based trend message based on recorded history
- Starter Kannada toggle for the dashboard intro
- Public, no-account Flask + MySQL dashboard and price history API
- Coffee Board daily PDF download and table extraction

## Important
- Sample SQL prices are marked DEMO ONLY and are not real market prices.
- Coffee Board Karnataka raw prices are state-level reference ranges, not a guaranteed Udupi buyer offer. ICO indicators are international reference prices and appear separately.
- The daily market report is fetched when the importer is run; it is not fetched on every dashboard request. Schedule it daily after confirming the manual import works.
- CSV history is monthly from January 1992 through September 2026 and is separate from daily Coffee Board report data.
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

For an existing database, first run `database/coffee_market_prices.sql` in MySQL Workbench. A new database gets this table from `database/schema.sql`. If the table already exists, also run `database/migrate_coffee_board_report_date.sql` once to add the PDF publication date column.

From the `CoffeePrice` folder, run:

```powershell
python scripts/import_coffee_board_pdf.py
```

The script opens the Coffee Board Market Info page, reads the report publication date, submits its daily-report form, downloads the PDF, and extracts the Karnataka raw-price ranges and ICO INR/kg indicators into the separate `coffee_market_prices` table. The app displays and charts each observation on the PDF publication date; the PDF's underlying price date is retained separately. Karnataka ranges are converted from INR per 50 kg bag to INR/kg by dividing both endpoints by 50; ICO values are already in INR/kg in the report. The unit selector converts displayed values between per kg and per bag. Re-running the script refreshes the same report date instead of duplicating it.

To backfill available archived reports for the last 30 calendar days, run:

```powershell
python scripts/backfill_coffee_board_archive.py
```

This scans the Coffee Board's month/date archive, imports the reports it has published in that window, and skips dates without a report. Use `--days 60` to request a different recent window, up to 90 days. The importers also rebuild `data/history/coffee_board_monthly.csv` from the first available report in each month and category. The CSV uses the month's first day as the chart date and retains both the report date and underlying price date. It is kept separate from the supplied Arabica/Robusta CSVs so unlike price series are not mixed. The daily importer updates SQL and refreshes the monthly CSV after each new report.

### Schedule the daily import on Windows

To create a Windows Task Scheduler task at 8:00 PM daily, open PowerShell in the `CoffeePrice` folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\register_daily_task.ps1
```

Choose another time with `-DailyAt "07:30PM"`. The task runs as the current Windows user when logged in, uses the project's Python environment if found, and writes output to `logs/coffee_board_daily.log`. The computer needs to be on and have internet access; a missed run starts when the user next logs in. Daily and 30-day chart ranges read SQL; 5-year and MAX ranges read CSV.
