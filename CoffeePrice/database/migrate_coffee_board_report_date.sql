USE coffeeprice;

-- Keep the PDF's actual price date in recorded_at and store its publication
-- date separately so dashboard dates match the report being displayed.
ALTER TABLE coffee_market_prices
  ADD COLUMN report_date DATE NULL AFTER recorded_at;

-- Existing rows predate report-date tracking. Backfill them with their known
-- stored date; rerun the archive importer afterward to populate true report dates.
UPDATE coffee_market_prices
SET report_date = recorded_at
WHERE report_date IS NULL;

ALTER TABLE coffee_market_prices
  MODIFY COLUMN report_date DATE NOT NULL,
  DROP INDEX uq_market_price_day,
  DROP INDEX idx_market_price_latest,
  ADD UNIQUE KEY uq_market_report_day
    (market_type, coffee_type, product_form, report_date),
  ADD INDEX idx_market_price_latest (market_type, report_date);
