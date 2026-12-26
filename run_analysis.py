from pathlib import Path
import json
import re
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "cleaned"
OUT = ROOT / "outputs"
CLEAN.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

LAUNCH = pd.Timestamp("2026-09-28 00:00:00")
NIGHT_START, NIGHT_END = 0, 4
CITY_MAP = {
    "bengaluru": "Bengaluru", "bengaluru ": "Bengaluru",
    "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}

def read_inputs():
    required = [
        "orders.csv", "customers.csv", "stores.csv", "riders.csv",
        "experiment_assignment.csv", "cost_rider_by_hour.csv", "cost_sheet.json"
    ]
    missing = [f for f in required if not (RAW / f).exists()]
    if missing:
        raise FileNotFoundError(
            "Missing files in data/raw: " + ", ".join(missing) +
            "\nCopy all supplied dataset files into the data/raw folder."
        )
    orders = pd.read_csv(RAW / "orders.csv")
    customers = pd.read_csv(RAW / "customers.csv")
    stores = pd.read_csv(RAW / "stores.csv")
    riders = pd.read_csv(RAW / "riders.csv")
    assignment = pd.read_csv(RAW / "experiment_assignment.csv")
    rider_cost = pd.read_csv(RAW / "cost_rider_by_hour.csv")
    with open(RAW / "cost_sheet.json", encoding="utf-8") as f:
        costs = json.load(f)
    return orders, customers, stores, riders, assignment, rider_cost, costs

def normalise_city(value):
    if pd.isna(value):
        return "Unknown"
    key = str(value).strip().lower()
    return CITY_MAP.get(key, str(value).strip().title())

def parse_created_at(row):
    value = str(row["created_at"]).strip()
    # Dataset description: legacy_pos timestamps ending in Z are UTC;
    # app timestamps are naive IST. Treat the source marker as authoritative.
    if value.endswith("Z"):
        ts = pd.to_datetime(value, utc=True).tz_convert("Asia/Kolkata")
        return ts.tz_localize(None)
    return pd.to_datetime(value, errors="coerce")

def wilson_ci(successes, total, alpha=0.05):
    if total == 0:
        return (np.nan, np.nan)
    z = stats.norm.ppf(1-alpha/2)
    p = successes/total
    den = 1 + z*z/total
    centre = (p + z*z/(2*total))/den
    half = z*np.sqrt((p*(1-p)/total) + z*z/(4*total*total))/den
    return centre-half, centre+half

def bootstrap_diff(a, b, reps=3000, seed=42):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if len(a) == 0 or len(b) == 0:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    diffs = np.empty(reps)
    for i in range(reps):
        diffs[i] = rng.choice(a, len(a), replace=True).mean() - rng.choice(b, len(b), replace=True).mean()
    return tuple(np.quantile(diffs, [0.025, 0.975]))

def main():
    orders, customers, stores, riders, assignment, rider_cost, costs = read_inputs()
    raw_rows = len(orders)
    raw_utc_rows = orders["created_at"].astype(str).str.endswith("Z").sum()

    # Keep a raw audit trail before changing anything.
    audit = []
    audit.append(("raw_order_rows", raw_rows, "Starting rows in orders.csv"))
    audit.append(("raw_utc_timestamp_rows", int(raw_utc_rows), "created_at strings ending in Z"))

    orders["city_original"] = orders["city"]
    orders["city"] = orders["city"].map(normalise_city)
    city_changed = int((orders["city_original"].astype(str).str.strip() != orders["city"]).sum())
    audit.append(("city_values_standardised", city_changed, "Mapped known aliases to four canonical city names"))

    utc_mask = orders["created_at"].astype(str).str.endswith("Z")
    orders["created_at_ist"] = pd.NaT
    if utc_mask.any():
        orders.loc[utc_mask, "created_at_ist"] = (
            pd.to_datetime(orders.loc[utc_mask, "created_at"], utc=True)
              .dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
        )
    if (~utc_mask).any():
        orders.loc[~utc_mask, "created_at_ist"] = pd.to_datetime(
            orders.loc[~utc_mask, "created_at"], errors="coerce"
        )
    if orders["created_at_ist"].isna().any():
        raise ValueError("Some created_at values could not be parsed. Inspect invalid timestamps before analysis.")
    orders["hour_ist"] = orders["created_at_ist"].dt.hour
    orders["is_night"] = orders["hour_ist"].between(0, 3)
    orders["week_start"] = orders["created_at_ist"].dt.to_period("W-SUN").dt.start_time

    # Refund rows are separate negative rows, linked by order_id with -R suffix.
    is_refund = orders["status"].astype(str).str.upper().eq("REFUNDED")
    refunds = orders.loc[is_refund].copy()
    refunds["parent_order_id"] = refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
    refunds["refund_gmv"] = refunds["gmv"].abs()
    refund_by_order = refunds.groupby("parent_order_id", as_index=False).agg(
        refunded_gmv=("refund_gmv", "sum"),
        refund_rows=("order_id", "count")
    )
    audit.append(("refund_rows_preserved_separately", len(refunds), "Negative refund rows linked to original order_id; not treated as delivered orders"))

    # Deduplicate order records by order_id. Different source-system copies may
    # have different timestamp representations, so exact-row dedupe is insufficient.
    before_dedupe = len(orders)
    orders = orders.sort_values(["order_id", "source_system"]).drop_duplicates("order_id", keep="first")
    removed_duplicates = before_dedupe - len(orders)
    audit.append(("duplicate_order_rows_removed", int(removed_duplicates), "One canonical row retained per order_id, after timestamp normalisation"))

    # Refund rows are not orders. Test and non-delivered records are excluded from
    # the analysis base, but retained in the raw files for auditability.
    delivered = orders[
        orders["status"].astype(str).str.upper().eq("DELIVERED") &
        (~orders["is_test"].astype(bool))
    ].copy()
    delivered = delivered.merge(refund_by_order, left_on="order_id", right_on="parent_order_id", how="left")
    delivered["refunded_gmv"] = delivered["refunded_gmv"].fillna(0.0)
    delivered["refund_rows"] = delivered["refund_rows"].fillna(0).astype(int)
    delivered["net_gmv"] = delivered["gmv"] - delivered["refunded_gmv"]
    audit.append(("test_order_rows_excluded_from_delivered_base", int(orders["is_test"].astype(bool).sum()), "Excluded test orders"))
    audit.append(("non_delivered_non_test_rows_excluded", int(((orders["status"].str.upper() != "DELIVERED") & (~orders["is_test"].astype(bool))).sum()), "Cancelled and refund rows are not delivered orders"))
    audit.append(("clean_delivered_orders", len(delivered), "Final delivered, non-test, de-duplicated order rows"))

    # Enrich with store night-enabled flag. The cost file specifies store-night
    # fixed cost allocated across orders at that store on that date.
    store_dim = stores[["store_id", "night_enabled"]].drop_duplicates("store_id")
    delivered = delivered.merge(store_dim, on="store_id", how="left")
    delivered["night_enabled"] = delivered["night_enabled"].fillna(False).astype(bool)
    delivered = delivered.merge(rider_cost, left_on="hour_ist", right_on="hour", how="left")
    if delivered["rider_cost_per_order"].isna().any():
        raise ValueError("Missing rider cost for one or more order hours.")
    delivered = delivered.merge(assignment[["customer_id", "experiment_group"]].drop_duplicates("customer_id"),
                                on="customer_id", how="left")

    since = delivered[delivered["created_at_ist"] >= LAUNCH].copy()
    since["period"] = np.where(since["is_night"], "Night", "Day")
    since["net_revenue"] = costs["gross_margin_on_goods"] * (since["gmv"] - since["discount"]) + since["delivery_fee"]
    # Refund effect on goods revenue: apply the same gross-margin rate to refunded GMV.
    since["net_revenue"] -= costs["gross_margin_on_goods"] * since["refunded_gmv"]
    since["packaging_cost"] = costs["packaging_cost_per_order"]

    # Allocate fixed store-night costs across orders at each night-enabled store/date.
    since["local_date"] = since["created_at_ist"].dt.date
    night_mask = since["is_night"] & since["night_enabled"]
    store_night_counts = since.loc[night_mask].groupby(["store_id", "local_date"]).size()
    since["store_night_cost_allocated"] = 0.0
    idx = since.index[night_mask]
    keys = list(zip(since.loc[idx, "store_id"], since.loc[idx, "local_date"]))
    per_order_fixed = [costs["night_store_cost_per_store_per_night_inr"] / store_night_counts[k] for k in keys]
    since.loc[idx, "store_night_cost_allocated"] = per_order_fixed
    since["contribution_margin"] = (
        since["net_revenue"] - since["rider_cost_per_order"]
        - since["packaging_cost"] - since["store_night_cost_allocated"]
    )

    # Enumerate every enabled store-night since launch, including zero-order nights.
    # Active store-night costs are divided among that store-night's orders above.
    # Zero-order store-night costs are allocated to the city's night economics.
    all_dates = pd.date_range(LAUNCH.normalize(), since["created_at_ist"].max().normalize(), freq="D")
    enabled = stores.loc[stores["night_enabled"].astype(bool), ["store_id", "city"]].drop_duplicates("store_id").copy()
    enabled["city"] = enabled["city"].map(normalise_city)
    all_sn = enabled.assign(_k=1).merge(pd.DataFrame({"local_date": list(all_dates.date), "_k": 1}), on="_k").drop(columns="_k")
    active_sn = since.loc[night_mask, ["store_id", "local_date"]].drop_duplicates()
    all_sn = all_sn.merge(active_sn.assign(has_order=True), on=["store_id", "local_date"], how="left")
    zero_sn = all_sn[all_sn["has_order"].isna()].copy()
    zero_store_nights = len(zero_sn)
    zero_store_night_cost = zero_store_nights * costs["night_store_cost_per_store_per_night_inr"]
    zero_cost_by_city = zero_sn.groupby("city").size().mul(costs["night_store_cost_per_store_per_night_inr"])
    audit.append(("zero_order_enabled_store_nights", int(zero_store_nights), "Store-nights with fixed cost but no delivered night orders"))
    audit.append(("fixed_cost_for_zero_order_store_nights_inr", float(zero_store_night_cost), "Included in night contribution margin by allocating to city night orders"))

    # Save clean data and audit.
    delivered.to_csv(CLEAN / "clean_delivered_orders.csv", index=False)
    refunds.to_csv(CLEAN / "refund_rows.csv", index=False)
    pd.DataFrame(audit, columns=["check", "rows_or_value", "fix_or_note"]).to_csv(OUT / "data_quality_audit.csv", index=False)

    # Q1-Q12 metrics.
    q1 = len(delivered)
    q2 = since.groupby("city", as_index=False)["net_gmv"].sum().sort_values("net_gmv", ascending=False)
    q3 = 100 * since["is_night"].mean()
    q4 = since.groupby("period")["gmv"].mean()
    q5 = since.assign(on_time=since["delivered_minutes"] <= since["promised_minutes"]).groupby("period")["on_time"].mean() * 100
    q6 = since.groupby("period")["contribution_margin"].sum() / since.groupby("period").size()
    night_orders_by_city = since.loc[since["is_night"]].groupby("city").size()
    night_margin_by_city = since.loc[since["is_night"]].groupby("city")["contribution_margin"].sum()
    for city, fixed_cost in zero_cost_by_city.items():
        if city in night_margin_by_city.index:
            night_margin_by_city.loc[city] -= fixed_cost
    q7 = (night_margin_by_city / night_orders_by_city).sort_values()
    if "Night" in q6.index:
        q6.loc["Night"] = (since.loc[since["is_night"], "contribution_margin"].sum() - zero_store_night_cost) / max(int(since["is_night"].sum()), 1)
    night_customer_counts = since.loc[since["is_night"]].groupby("customer_id").size()
    q8 = 100 * (night_customer_counts.ge(2).mean() if len(night_customer_counts) else np.nan)
    q9 = since.groupby("period").agg(gmv=("gmv","sum"), refunded_gmv=("refunded_gmv","sum"))
    q9["refund_rate_pct"] = 100*q9["refunded_gmv"]/q9["gmv"]

    # Experiment: include all assigned users, including those with zero orders.
    exp_users = assignment[["customer_id", "experiment_group"]].drop_duplicates("customer_id").copy()
    night_counts = since.loc[since["is_night"]].groupby("customer_id").size().rename("night_orders")
    exp_users = exp_users.merge(night_counts, on="customer_id", how="left")
    exp_users["night_orders"] = exp_users["night_orders"].fillna(0)
    exp_users["night_conversion"] = (exp_users["night_orders"] > 0).astype(int)
    exp_users["total_orders"] = exp_users["customer_id"].map(since.groupby("customer_id").size()).fillna(0)
    # AOV and margin below are conditional on being a purchaser; non-buyers are
    # excluded from these two descriptive metrics, not treated as zero-value orders.
    exp_users["aov_user"] = exp_users["customer_id"].map(since.groupby("customer_id")["gmv"].mean())
    exp_users["margin_user"] = exp_users["customer_id"].map(since.groupby("customer_id")["contribution_margin"].mean())
    exp_summary = exp_users.groupby("experiment_group").agg(
        assigned_users=("customer_id","nunique"),
        night_orders=("night_orders","sum"),
        night_orders_per_assigned_user=("night_orders","mean"),
        night_conversion=("night_conversion","mean"),
        total_orders_per_assigned_user=("total_orders","mean"),
        mean_customer_aov=("aov_user","mean"),
        mean_customer_margin=("margin_user","mean")
    ).reset_index()
    free_mask = exp_users["experiment_group"].eq("free_delivery")
    control_mask = exp_users["experiment_group"].eq("control")
    metric_specs = {
        "night_orders_per_assigned_user": "night_orders",
        "night_conversion": "night_conversion",
        "total_orders_per_assigned_user": "total_orders",
        "mean_customer_aov": "aov_user",
        "mean_customer_margin": "margin_user",
    }
    test_rows = []
    for metric, col in metric_specs.items():
        a = exp_users.loc[free_mask, col].to_numpy(dtype=float)
        b = exp_users.loc[control_mask, col].to_numpy(dtype=float)
        diff = float(np.nanmean(a) - np.nanmean(b))
        lo, hi = bootstrap_diff(a, b, reps=3000, seed=42)
        test = stats.ttest_ind(a, b, equal_var=False, nan_policy="omit")
        relative_lift = (diff / np.nanmean(b) * 100) if np.nanmean(b) != 0 else np.nan
        test_rows.append({"metric": metric, "free_delivery_mean": np.nanmean(a), "control_mean": np.nanmean(b),
                          "difference": diff, "relative_lift_pct": relative_lift,
                          "difference_ci95_low": lo, "difference_ci95_high": hi,
                          "welch_p_value": test.pvalue})
    lift_row = next(r for r in test_rows if r["metric"] == "night_orders_per_assigned_user")
    lift = lift_row["relative_lift_pct"]
    ci_low, ci_high = lift_row["difference_ci95_low"], lift_row["difference_ci95_high"]
    exp_summary.to_csv(OUT / "experiment_summary.csv", index=False)
    exp_users.to_csv(OUT / "experiment_user_level.csv", index=False)
    pd.DataFrame(test_rows).to_csv(OUT / "experiment_test.csv", index=False)

    # Randomisation balance: compare city mix between assigned groups.
    cust = customers[["customer_id", "city", "signup_date"]].copy()
    cust["city"] = cust["city"].map(normalise_city)
    balance = exp_users[["customer_id", "experiment_group"]].merge(cust, on="customer_id", how="left")
    city_balance = pd.crosstab(balance["city"], balance["experiment_group"])
    chi2, chi_p, _, _ = stats.chi2_contingency(city_balance) if city_balance.size else (np.nan, np.nan, None, None)
    pd.DataFrame([{"check": "city_distribution_chi_square", "statistic": chi2, "p_value": chi_p}]).to_csv(OUT / "randomisation_balance.csv", index=False)

    # Week-by-week novelty check.
    since["week"] = since["created_at_ist"].dt.to_period("W-SUN").astype(str)
    weekly = since.loc[since["is_night"]].groupby(["week","experiment_group"]).agg(
        night_orders=("order_id","nunique"),
        night_gmv=("gmv","sum"),
        night_margin=("contribution_margin","mean")
    ).reset_index()
    weekly.to_csv(OUT / "weekly_night_experiment.csv", index=False)

    # Hour-band and city economics.
    def hour_band(h):
        if 0 <= h <= 3: return "00-04 Night"
        if 4 <= h <= 7: return "04-08"
        if 8 <= h <= 11: return "08-12"
        if 12 <= h <= 15: return "12-16"
        if 16 <= h <= 19: return "16-20"
        return "20-24"
    since["hour_band"] = since["hour_ist"].map(hour_band)
    since.to_csv(CLEAN / "orders_since_launch_dashboard.csv", index=False)
    economics = since.groupby(["city","hour_band"], as_index=False).agg(
        orders=("order_id","nunique"),
        gmv=("gmv","sum"),
        net_revenue=("net_revenue","sum"),
        rider_cost=("rider_cost_per_order","sum"),
        packaging_cost=("packaging_cost","sum"),
        store_cost=("store_night_cost_allocated","sum"),
        total_contribution_margin=("contribution_margin","sum"),
        contribution_margin_per_order=("contribution_margin","mean")
    )
    economics.to_csv(OUT / "unit_economics_city_hour_band.csv", index=False)

    # Answer table, with query descriptions (SQL versions are in sql/business_questions.sql).
    answers = [
        ("Q1","Delivered, non-test, deduplicated orders across all dates",q1),
        ("Q2","Net GMV by city since launch (GMV minus linked refunds)",q2.to_dict(orient="records")),
        ("Q3","Night delivered orders / all delivered orders since launch * 100",q3),
        ("Q4","Mean GMV by Night and Day since launch",q4.to_dict()),
        ("Q5","Delivered within promised_minutes / delivered orders * 100",q5.to_dict()),
        ("Q6","Mean contribution margin by Night and Day",q6.to_dict()),
        ("Q7","City with lowest mean night contribution margin per order",q7.to_dict()),
        ("Q8","Customers with >=2 night orders / customers with >=1 night order * 100",q8),
        ("Q9","Linked refunded GMV / GMV * 100 by Night and Day",q9.reset_index().to_dict(orient="records")),
        ("Q10","Extra rows removed when retaining one row per order_id",removed_duplicates),
        ("Q11","Raw created_at strings ending in Z (UTC)",int(raw_utc_rows)),
        ("Q12","Night orders per assigned user by group and free-delivery lift",{"groups":exp_summary.to_dict(orient="records"),"lift_pct":lift,"difference_ci95":[ci_low,ci_high],"welch_p_value":lift_row["welch_p_value"]})
    ]
    pd.DataFrame(answers, columns=["question","calculation_or_query_description","answer"]).to_csv(OUT / "answer_table.csv", index=False)
    print("\nANALYSIS COMPLETE")
    print(f"Raw rows: {raw_rows:,}; clean delivered orders: {q1:,}; duplicate rows removed: {removed_duplicates:,}; UTC rows: {raw_utc_rows:,}")
    print("\nQ2 Net GMV by city:\n", q2.to_string(index=False))
    print("\nQ3 Night share (%):", round(q3, 2))
    print("\nQ4 AOV:\n", q4.to_string())
    print("\nQ5 On-time %:\n", q5.to_string())
    print("\nQ6 Contribution margin/order:\n", q6.to_string())
    print("\nQ7 Night margin/order by city (lowest first):\n", q7.to_string())
    print("\nQ8 Night repeat rate (%):", round(q8, 2))
    print("\nQ9 Refund rates:\n", q9.to_string())
    print("\nQ12 Experiment summary:\n", exp_summary.to_string(index=False))
    print("\nSaved output files in:", OUT)

if __name__ == "__main__":
    main()
