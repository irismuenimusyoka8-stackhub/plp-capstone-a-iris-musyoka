# Dataset Documentation & Ethics / Privacy Statement

## Source, Licence, and Access
* **Source:** Reproducible synthetic retail & e-commerce dataset generated via `data/generate_retail_data.py` (`seed = 42`), modeled on Duka Electronics Kenya omnichannel retail operations.
* **Licence:** MIT License (reproducible coursework/portfolio dataset; no third-party proprietary or restricted data).
* **Date Accessed / Generated:** December 2026 (`2026-12-06`).

## Table Grains and Fields
* **`customers`** (Grain: 1 row per registered customer, `customer_id`):
  * Raw fields: `customer_id`, `full_name`, `email`, `phone_number`, `region`, `acquisition_channel`, `signup_date`.
  * Clean analytical fields: `customer_id`, `customer_token`, `region`, `acquisition_channel`, `signup_date`.
* **`products`** (Grain: 1 row per catalog SKU, `product_id`):
  * Fields: `product_id`, `product_name`, `category`, `unit_cost`, `unit_price`.
* **`orders`** (Grain: 1 row per order line item, `order_line_id`):
  * Fields: `order_line_id`, `order_id`, `customer_id`, `product_id`, `order_date`, `quantity`, `discount_pct`, `order_status` (plus derived `gross_revenue`, `net_revenue`, `gross_profit` in analysis).

## Ethics and Privacy Statement
* **Personal & Sensitive Fields Identified:** `full_name`, `email`, and `phone_number` in the raw `customers` table represent personally identifiable information (PII).
* **Removal & Pseudonymisation:** `src/cleaning.py` drops direct contact identifiers (`full_name`, `email`, `phone_number`) before persisting clean analytical tables and replaces `customer_id` with a deterministic salted/hashed pseudonym (`customer_token`) for downstream analysis.
* **Why Published Outputs Cannot Identify Individuals:** All GitHub commits, SQLite tables, charts, dashboard visuals, Excel tables, and executive reports contain only aggregated metrics (regional totals, category performance, cohort retention, and RFM segments) with minimum group sizes, preventing re-identification of any individual.
