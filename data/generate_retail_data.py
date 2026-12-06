from pathlib import Path
import numpy as np
import pandas as pd


def generate_retail_dataset(seed: int = 42, output_dir: str = "data/raw") -> dict[str, pd.DataFrame]:
    """Generate synthetic Track A retail & e-commerce tables with realistic quality issues."""
    rng = np.random.default_rng(seed)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # 1. Customers table (2,500 rows, including PII fields for privacy & pseudonymisation demo)
    n_customers = 2500
    first_names = ["Amina", "Brian", "Chebet", "David", "Faith", "Grace", "Hassan", "Ivy", "Kevin", "Mercy"]
    last_names = ["Kamau", "Ochieng", "Kiptoo", "Wanjiku", "Mutua", "Otieno", "Njeri", "Mwangi", "Kariuki", "Hassan"]
    regions = ["Nairobi", "Rift Valley", "Central", "Coast", "Western", "Nyanza"]
    region_probs = [0.36, 0.18, 0.15, 0.13, 0.10, 0.08]
    channels = ["Organic Search", "Paid Social", "Referral", "Direct App", "Affiliate"]

    signup_dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(
        rng.integers(0, 600, size=n_customers), unit="D"
    )

    customers = pd.DataFrame({
        "customer_id": [f"CUST-{i:05d}" for i in range(1, n_customers + 1)],
        "full_name": [
            f"{rng.choice(first_names)} {rng.choice(last_names)}" for _ in range(n_customers)
        ],
        "email": [f"user{i:05d}@example.co.ke" for i in range(1, n_customers + 1)],
        "phone_number": [f"+2547{rng.integers(10000000, 99999999)}" for _ in range(n_customers)],
        "region": rng.choice(regions, size=n_customers, p=region_probs),
        "acquisition_channel": rng.choice(channels, size=n_customers),
        "signup_date": signup_dates.strftime("%Y-%m-%d"),
    })

    # Inject minor casing inconsistency in region on ~1.5% of rows
    dirty_reg_idx = rng.choice(n_customers, size=38, replace=False)
    customers.loc[dirty_reg_idx, "region"] = customers.loc[dirty_reg_idx, "region"].str.lower()

    # 2. Products table (48 rows across 5 categories)
    catalog_specs = [
        ("Smartphones", "Smart", 14000, 42000, 12),
        ("Laptops", "Book", 38000, 95000, 10),
        ("Audio", "Sound", 1800, 14500, 9),
        ("Home Appliances", "Home", 4500, 52000, 9),
        ("Accessories", "Acc", 600, 6500, 8),
    ]
    prod_rows = []
    p_counter = 1
    for cat, prefix, min_cost, max_cost, count in catalog_specs:
        for _ in range(count):
            cost = int(rng.integers(min_cost, max_cost))
            markup = float(rng.uniform(1.18, 1.55))
            price = int(round(cost * markup, -1))
            prod_rows.append({
                "product_id": f"PROD-{p_counter:04d}",
                "product_name": f"Duka {prefix} Series {p_counter}",
                "category": cat,
                "unit_cost": cost,
                "unit_price": price,
            })
            p_counter += 1
    products = pd.DataFrame(prod_rows)

    # 3. Orders table (15,000 order line rows)
    n_orders = 15000
    sampled_cust_idx = rng.integers(0, n_customers, size=n_orders)
    sampled_prod_idx = rng.integers(0, len(products), size=n_orders)

    cust_ids = customers["customer_id"].iloc[sampled_cust_idx].to_numpy()
    cust_signups = pd.to_datetime(customers["signup_date"].iloc[sampled_cust_idx]).to_numpy()
    prod_ids = products["product_id"].iloc[sampled_prod_idx].to_numpy()

    # Valid order dates occur between signup_date and 2025-12-31
    end_bound = np.datetime64("2025-12-31")
    order_dates = []
    for s_date in cust_signups:
        s_np = np.datetime64(s_date, "D")
        max_days = max(1, int((end_bound - s_np) / np.timedelta64(1, "D")))
        offset = int(rng.integers(0, max_days + 1))
        order_dates.append(str(s_np + np.timedelta64(offset, "D")))

    quantities = rng.choice([1, 1, 1, 2, 2, 3, 4], size=n_orders)
    discounts = rng.choice([0.0, 0.0, 0.05, 0.10, 0.15, 0.20], size=n_orders)
    statuses = rng.choice(
        ["Completed", "Completed", "Completed", "Completed", "Returned", "Cancelled"],
        size=n_orders,
    )

    orders = pd.DataFrame({
        "order_line_id": [f"OL-{i:06d}" for i in range(1, n_orders + 1)],
        "order_id": [f"ORD-{(i // 2) + 1:06d}" for i in range(n_orders)],
        "customer_id": cust_ids,
        "product_id": prod_ids,
        "order_date": order_dates,
        "quantity": quantities,
        "discount_pct": discounts,
        "order_status": statuses,
    })

    # Inject realistic data quality issues for the 6-dimension audit:
    # - Duplicate order lines (25 rows)
    dup_indices = rng.choice(n_orders, size=25, replace=False)
    orders = pd.concat([orders, orders.iloc[dup_indices]], ignore_index=True)

    # - Missing discount_pct or quantity (40 rows)
    miss_disc = rng.choice(len(orders), size=25, replace=False)
    orders.loc[miss_disc, "discount_pct"] = np.nan
    miss_qty = rng.choice(len(orders), size=15, replace=False)
    orders.loc[miss_qty, "quantity"] = np.nan

    # - Invalid non-positive quantities (18 rows)
    bad_qty = rng.choice(len(orders), size=18, replace=False)
    orders.loc[bad_qty, "quantity"] = rng.choice([-1, 0], size=18)

    # - Pre-signup dates (12 rows)
    early_dates = rng.choice(len(orders), size=12, replace=False)
    orders.loc[early_dates, "order_date"] = "2023-11-15"

    # - Inconsistent status casing (30 rows)
    case_status = rng.choice(len(orders), size=30, replace=False)
    orders.loc[case_status, "order_status"] = orders.loc[case_status, "order_status"].str.upper()

    customers.to_csv(out_path / "customers.csv", index=False)
    products.to_csv(out_path / "products.csv", index=False)
    orders.to_csv(out_path / "orders.csv", index=False)

    return {"customers": customers, "products": products, "orders": orders}


if __name__ == "__main__":
    generate_retail_dataset()
    print("Generated customers.csv, products.csv, and orders.csv in data/raw/")
