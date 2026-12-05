USE coffeeprice;

CREATE TABLE IF NOT EXISTS coffee_market_prices (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  market_type VARCHAR(30) NOT NULL,
  coffee_type ENUM('Arabica','Robusta') NOT NULL,
  product_form VARCHAR(40) NOT NULL,
  price_low DECIMAL(12,2) NOT NULL,
  price_high DECIMAL(12,2) NOT NULL,
  unit VARCHAR(20) NOT NULL DEFAULT 'INR/kg',
  source VARCHAR(255) NOT NULL,
  recorded_at DATE NOT NULL,
  report_date DATE NOT NULL,
  UNIQUE KEY uq_market_report_day (market_type, coffee_type, product_form, report_date),
  INDEX idx_market_price_latest (market_type, report_date)
);
