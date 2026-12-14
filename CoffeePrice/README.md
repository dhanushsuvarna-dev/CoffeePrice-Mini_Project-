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
5. Copy `.env.example` to `.env` and enter your MySQL password and Gemini API key. Keep both values in `.env`; do not commit or share that file.
6. Start the app:
   ```powershell
   python app.py
   ```
7. Visit `http://127.0.0.1:5000`.

## Security notes
- Keep `.env` private and out of GitHub. For a deployment, set a strong random `SECRET_KEY`, `FLASK_DEBUG=false`, and `COOKIE_SECURE=true` when serving over HTTPS. `COOKIE_SECURE=false` is only for local HTTP development.
- `python app.py` uses Flask's development server; do not expose it as a public production service. Deploy behind a production WSGI server and HTTPS.
- Before making the Gemini chat publicly available, add request rate limiting and configure a usage quota in Google AI Studio so automated requests cannot consume the key's allowance.
- The app currently uses the configured MySQL account for database connections. A deployed version should use a dedicated MySQL user with only the permissions it needs instead of `root`.

## What's included
- Responsive CoffeePrice dashboard using the uploaded visual direction
- Coffee Board Karnataka raw coffee ranges for Arabica/Robusta Parchment/Cherry
- Separate Coffee Board ICO Arabica and Robusta international indicator cards
- Market ranges and history can switch between INR per kg and INR per 50 kg bag; market records are stored per kg
- Karnataka price cards show lower- and upper-range movement versus the previous Coffee Board report, using the selected unit
- Coffee value calculator for whole 50 kg bags
- Trends uses Karnataka Coffee Board reports for 7 reports, 30 days, 1 year, 2 years, and 5 years; selecting MAX automatically switches to international monthly history
- Coffee Board monthly snapshot CSV for longer Karnataka raw range and ICO charts
- Separate seven-day Karnataka price outlook with a forecast chart, daily table, and Hold/Sell suggestions
- Kannada toggle for dashboard labels, calculator, price units, and chart messages
- English/Kannada AI help chat powered by Gemini through the Flask backend; the API key stays out of browser code
- Public, no-account Flask + MySQL dashboard and price history API
- Coffee Board daily PDF download and table extraction

## Important
- The chatbot sends its question and recent conversation to Gemini to generate an answer. Configure `GEMINI_API_KEY` in your ignored local `.env`; the key must never be added to JavaScript, templates, or GitHub. Check your Google AI Studio quota and billing for the selected model.
- Sample SQL prices are marked DEMO ONLY and are not real market prices.
- Coffee Board Karnataka raw prices are state-level reference ranges, not a guaranteed Udupi buyer offer. ICO indicators are international reference prices and appear separately.
- The daily market report is fetched when the importer is run; it is not fetched on every dashboard request. Schedule it daily after confirming the manual import works.
- CSV history is monthly from January 1992 through September 2026 and is separate from daily Coffee Board report data.
- The farmer-facing app has no login, registration, or public price-edit endpoint. Historical records are loaded through the local CSV importer.
- The seven-day forecast fits a simple trend to recent Coffee Board reports and only labels a projected fall as Sell when it exceeds the recent rolling backtest error. Hold/Sell labels are suggestions, not guaranteed predictions or personalized financial advice; actual buyer offers can differ.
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

The script opens the Coffee Board Market Info page, reads the report publication date, submits its daily-report form, downloads the PDF, saves a copy under `data/coffee_board_pdfs/YYYY/MM/`, and extracts the Karnataka raw-price ranges and ICO INR/kg indicators into the separate `coffee_market_prices` table. The app displays and charts each observation on the PDF publication date; the PDF's underlying price date is retained separately. Karnataka ranges are converted from INR per 50 kg bag to INR/kg by dividing both endpoints by 50; ICO values are already in INR/kg in the report. The unit selector converts displayed values between per kg and per bag. Re-running the script refreshes the same report date instead of duplicating it.

To backfill available archived reports for the last 30 calendar days, run:

```powershell
python scripts/backfill_coffee_board_archive.py
```

This scans the Coffee Board's month/date archive, imports and saves only the reports listed for that window, and skips unlisted dates. Weekends and holidays commonly have no report, so those missing dates are expected and are not reported as failed imports. A month with no published reports is shown as such; archive or PDF errors are listed separately. Use `--days 60` for another recent window, up to 90 days. To backfill a longer range, the importer processes one calendar month at a time, commits each month to MySQL, saves downloaded PDFs in `data/coffee_board_pdfs/YYYY/MM/`, and can be rerun safely. For example, this requests a five-year window ending today:

```powershell
python scripts/backfill_coffee_board_archive.py --start-date 2021-12-09 --end-date 2026-12-09
```

The archive may not contain every month or every calendar day; the script reports unavailable dates/months and imports the reports it can parse. The process rebuilds two CSVs: `data/history/coffee_board_monthly.csv` keeps the first available report in each month as a dated snapshot, while `data/history/coffee_board_monthly_training.csv` averages the available daily Karnataka low/high ranges and their midpoint for each month and product form. The monthly training CSV is separate from the international Arabica/Robusta history CSVs. The seven-day Future Price page reads daily Karnataka report observations directly from MySQL. The daily importer refreshes these CSVs after each new report.

If archive-page fetching fails, download the report PDFs manually and place them under `data/coffee_board_manual_pdfs/`. Name every file with its **Coffee Board publication date** in `YYYY-MM-DD.pdf` format (for example, `2026-12-04.pdf`), and use the same date in the report's subfolder if you want to organize them by year/month. The importer reads that filename date as the report date; it separately keeps the quote dates extracted from inside the PDF. Then run:

```powershell
python scripts/import_local_coffee_board_pdfs.py
```

This scans subfolders recursively, parses Karnataka raw-price ranges with `pdfplumber`, imports or refreshes their rows in MySQL, and rebuilds both Coffee Board CSV files. This historical training import focuses on Karnataka prices; it does not require the PDF's ICO section. Re-running it is safe for the same report dates. PDFs that are not daily price reports or have incorrectly named files are skipped with an error message. Invalid individual price ranges are omitted rather than guessed. Do not use a quote date printed inside the report as the publication date when naming the file.

### Seven-day Future Price page

Open `/future-price` from the **Future Price** navigation link. The seven-day Karnataka outlook uses a Holt damped-trend model fitted to the latest 30 report observations. It backtests seven-day projections at weekly origins over recent history and shows the resulting mean absolute error (MAE). A row is labeled **Sell** only when its projected drop from the latest midpoint exceeds that MAE; otherwise it is labeled **Hold**. These are color-coded suggestions, not guaranteed or personalized advice. The page uses actual MySQL Coffee Board reports; the training PDFs must first be imported into `coffee_market_prices`.

The same page also shows a separate 12-month international reference outlook. A pure-Python seasonal-trend method blends each calendar month's historical average movement with the recent 12-month trend, damping the trend farther into the forecast. The page displays long-run month-of-year direction and movement, and compares rolling 12-month forecast MAE with a same-month-last-year seasonal-naive baseline. This avoids compiled scientific-package dependencies. International indicator prices are context only and are not Karnataka farm-gate forecasts.

### Schedule the daily import on Windows

To create a Windows Task Scheduler task at 8:00 PM daily, open PowerShell in the `CoffeePrice` folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\register_daily_task.ps1
```

Choose another time with `-DailyAt "07:30PM"`. The task runs as the current Windows user when logged in, uses the project's Python environment if found, and writes output to `logs/coffee_board_daily.log`. The computer needs to be on and have internet access; a missed run starts when the user next logs in. Trends reads daily Karnataka records from MySQL for 7 reports, 30 days, 1 year, 2 years, and 5 years. Selecting MAX reads the monthly Arabica/Robusta international history CSV.
