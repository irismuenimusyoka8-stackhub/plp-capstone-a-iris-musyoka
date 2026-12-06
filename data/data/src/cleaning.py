from __future__ import annotations

import hashlib
import numpy as np
import pandas as pd


def clean_retail_data(
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    orders_df: pd.DataFrame,
    salt: str = "duka_capstone_2026",
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Clean customers, products, and orders tables and return cleaned data plus a cleaning log."""
    log_rows: list[dict[str, object]] = []

    cust = customers_df.copy()
    prod = products_df.copy()
    ords = orders_df.copy()

    def record_log(table: str, step: str, rows_affected: int, rationale: str) -> None:
        log_rows.append({
            "table_name": table,
            "step": step,
            "rows_affected": int(rows_affected),
            "rationale": rationale,
        })

    # 1. Clean customers: pseudonymise customer_id and drop PII columns
    cust["region"] = cust["region"].astype(str).str.strip().str.title()
    cust["signup_date"] = pd.to_datetime(cust["signup_date"], errors="coerce")
    cust["customer_token"] = cust["customer_id"].apply(
        lambda cid: hashlib.sha256(f"{salt}:{cid}".encode("utf-8")).hexdigest()[:12]
    )
    pii_cols = [c for c in ["full_name", "email", "phone_number"] if c in cust.columns]
    cust = cust.drop(columns=pii_cols)
    record_log("customers", "drop_pii_and_pseudonymise", len(cust), "Removed direct PII fields and added customer_token.")

    # 2. Clean products: ensure numeric costs and prices
    prod["unit_cost"] = pd.to_numeric(prod["unit_cost"], errors="coerce")
    prod["unit_price"] = pd.to_numeric(prod["unit_price"], errors="coerce")
    before_prod = len(prod)
    prod = prod.dropna(subset=["product_id", "unit_cost", "unit_price"])
    prod = prod[(prod["unit_cost"] > 0) & (prod["unit_price"] >= prod["unit_cost"])].copy()
    record_log("products", "validate_pricing", before_prod - len(prod), "Removed products with invalid or inverted cost/price.")

    # 3. Clean orders: deduplicate order lines, standardise casing, impute missing values, filter invalid dates/qty
    before_dups = len(ords)
    ords = ords.drop_duplicates(subset=["order_line_id"], keep="first").copy()
    record_log("orders", "deduplicate_order_lines", before_dups - len(ords), "Removed duplicate order_line_id records.")

    ords["order_status"] = ords["order_status"].astype(str).str.strip().str.title()
    ords["order_date"] = pd.to_datetime(ords["order_date"], errors="coerce")

    missing_disc = int(ords["discount_pct"].isna().sum())
    ords["discount_pct"] = pd.to_numeric(ords["discount_pct"], errors="coerce").fillna(0.0).clip(0.0, 0.60)
    record_log("orders", "impute_missing_discount", missing_disc, "Filled missing discount_pct with 0.0 and bounded to [0, 0.60].")

    ords["quantity"] = pd.to_numeric(ords["quantity"], errors="coerce")
    before_qty = len(ords)
    ords = ords.dropna(subset=["quantity", "order_date", "customer_id", "product_id"])
    ords = ords[ords["quantity"] > 0].copy()
    ords["quantity"] = ords["quantity"].astype(int)
    record_log("orders", "filter_positive_quantity", before_qty - len(ords), "Dropped rows with missing or non-positive quantity.")

    # Join signup_date temporarily to remove pre-signup orders
    merged_dates = ords.merge(cust[["customer_id", "signup_date"]], on="customer_id", how="left")
    valid_mask = merged_dates["order_date"] >= merged_dates["signup_date"]
    before_date = len(ords)
    ords = ords.loc[valid_mask.to_numpy()].copy()
    record_log("orders", "filter_post_signup_dates", before_date - len(ords), "Excluded orders occurring before customer signup_date.")

    # Add financial columns for downstream SQL & Python analysis
    ords = ords.merge(prod[["product_id", "unit_cost", "unit_price"]], on="product_id", how="left")
    ords["gross_amount"] = (ords["quantity"] * ords["unit_price"]).round(2)
    ords["net_revenue"] = (ords["quantity"] * ords["unit_price"] * (1.0 - ords["discount_pct"])).round(2)
    ords["total_cost"] = (ords["quantity"] * ords["unit_cost"]).round(2)
    ords["gross_profit"] = (ords["net_revenue"] - ords["total_cost"]).round(2)
    ords = ords.drop(columns=["unit_cost", "unit_price"])

    # Format dates as ISO strings for clean SQLite storage
    cust["signup_date"] = cust["signup_date"].dt.strftime("%Y-%m-%d")
    ords["order_date"] = ords["order_date"].dt.strftime("%Y-%m-%d")

    cleaning_log = pd.DataFrame(log_rows)
    return {"customers": cust, "products": prod, "orders": ords}, cleaning_log
