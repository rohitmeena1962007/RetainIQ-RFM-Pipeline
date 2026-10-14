-- Database: online_retail_db
-- Schema definition for Online Retail Events pipeline

DROP TABLE IF EXISTS online_retail_events CASCADE;

CREATE TABLE online_retail_events (
    id SERIAL PRIMARY KEY,
    invoice_no VARCHAR(20) NOT NULL,
    stock_code VARCHAR(20) NOT NULL,
    description TEXT,
    quantity INTEGER NOT NULL,
    invoice_date TIMESTAMP NOT NULL,
    unit_price NUMERIC(10, 2) NOT NULL,
    customer_id VARCHAR(20) NOT NULL,
    country VARCHAR(100) NOT NULL,
    total_amount NUMERIC(10, 2) NOT NULL
);

-- Performance Indexes for Analytics Queries (Cohorts & RFM)
CREATE INDEX idx_events_customer_id ON online_retail_events(customer_id);
CREATE INDEX idx_events_invoice_date ON online_retail_events(invoice_date);
CREATE INDEX idx_events_invoice_no ON online_retail_events(invoice_no);
