"""
Data loading & cleaning helpers for the Ali Baba's Shawarma dashboard.

DATA FILE CONVENTION — drop any number of monthly Uber Eats exports into
data/ using these filename prefixes and they'll be picked up automatically,
no code changes needed:

    ratings_*.csv          -> customer ratings/reviews  (matches ratings.csv's own column layout)
    sales_order_*.csv      -> order-level "Payment details" raw exports (2 header rows)
    sales_items_*.csv      -> item-level "Payment details" raw exports (2 header rows)
    payout_summary_*.csv   -> "Payout summary" raw exports (1 header row)
    menu_item_reviews*.csv -> item-level review exports
    order_history*.csv     -> order-history / ops exports
"""
import glob
import os
import re
from typing import Optional
import pandas as pd
import streamlit as st

DATA_DIR = "data"

# Only the sales columns we actually surface in the dashboard.
# (The raw export has 80 columns full of tax/fee breakdown fields.)
SALES_COLUMNS = [
    "Shop name", "Order ID", "Order date", "Order confirmed time",
    "Dining mode", "Payment Mode", "Order channel", "Order status",
    "Customer Uber Membership Status", "Sales (excl. tax)",
    "Subtotal", "Delivery Fee", "Total order (incl. tax)",
    "Marketplace Fee", "Tips", "Total payout ",
]

PAYOUT_SUMMARY_COLUMNS = [
    "Shop name", "Order Count", "Sales (excl. tax)", "Subtotal", "Delivery Fee",
    "Total order (incl. tax)", "Marketplace Fee", "Tips", "Total payout ",
    "Payout date", "Payout status",
]

NUMERIC_ORDER_HISTORY_COLS = [
    "Ticket size", "Time to confirm", "Original prep time", "Increased prep time",
    "Total delivery time", "Courier waiting time (restaurant)",
    "Avoidable courier waiting time (restaurant)", "Courier waiting time (eater)",
    "Total prep & hand-off time", "Order duration", "Menu item count",
]


def _files(pattern: str) -> list:
    return sorted(glob.glob(os.path.join(DATA_DIR, pattern)))


# ---------------------------------------------------------------------------
# Branch-name helpers
# ---------------------------------------------------------------------------
# Every export prefixes the branch name with some spelling of "Ali Baba's
# (Shawarma)". We strip that so filters/labels show only the branch itself
# (e.g. "Queen St E" instead of "Ali Baba's Shawarma (Queen st E)"), spelled
# out in full rather than getting clipped by the UI.
_PREFIX_RE = re.compile(r"^Ali\s*Baba'?s(\s*Shawarma)?\s*", re.IGNORECASE)


def branch_label(full_name: str) -> str:
    """'Ali Baba's Shawarma (Queen st E)' -> 'Queen St E'."""
    if not isinstance(full_name, str):
        return full_name
    name = _PREFIX_RE.sub("", full_name).strip()
    m = re.match(r"^\((.+)\)$", name)
    if m:
        name = m.group(1)
    return " ".join(w if w in ("&", "and") else w[:1].upper() + w[1:] for w in name.split())


def canonicalize_restaurant(series: pd.Series) -> pd.Series:
    """Rewrite every spelling/casing variant of a branch name (across different
    export files, e.g. "Ali Baba's (Danforth)" vs "Ali Baba's Shawarma
    (danforth)") onto one single canonical string, so the SAME physical branch
    never gets split into multiple rows/filter entries just because two CSV
    exports formatted its name slightly differently."""
    def _canon(x):
        if not isinstance(x, str) or not x.strip():
            return x
        label = branch_label(x)
        return f"Ali Baba's Shawarma ({label})" if label else x
    return series.map(_canon)


def build_branch_maps(*name_series: pd.Series):
    """Given one or more Series of full restaurant names, return
    (label_to_full, full_to_label, sorted_labels) so the UI can filter on
    short labels while every downstream dataframe still filters on the
    original full 'Restaurant' values."""
    full_names = set()
    for s in name_series:
        if s is not None:
            full_names |= set(s.dropna().unique())

    full_to_label = {name: branch_label(name) for name in full_names}
    label_to_fulls = {}
    for full, label in full_to_label.items():
        label_to_fulls.setdefault(label, []).append(full)

    sorted_labels = sorted(label_to_fulls.keys())
    return label_to_fulls, full_to_label, sorted_labels


# ---------------------------------------------------------------------------
# Ratings (customer + delivery reviews) — merges any number of ratings_*.csv
# ---------------------------------------------------------------------------
@st.cache_data
def load_ratings() -> pd.DataFrame:
    frames = []
    for path in _files("ratings_*.csv"):
        try:
            frames.append(pd.read_csv(path))
        except Exception:
            continue
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if df.empty:
        return df
    df = df.drop_duplicates().reset_index(drop=True)
    df["Date ordered"] = pd.to_datetime(df["Date ordered"], errors="coerce")
    df["Rating date"] = pd.to_datetime(df["Rating date"], errors="coerce")
    df["Rating value"] = pd.to_numeric(df["Rating value"], errors="coerce")
    df["Order ID"] = df["Order ID"].astype(str).str.lstrip("#")
    df["Restaurant"] = canonicalize_restaurant(df["Restaurant"].astype(str).str.strip())
    df["Period"] = df["Date ordered"].dt.to_period("M").astype(str)
    return df


# ---------------------------------------------------------------------------
# Sales / payout (order-level financials) — merges any number of sales_order_*.csv
# ---------------------------------------------------------------------------
def _load_raw_sales_export(path: str) -> Optional[pd.DataFrame]:
    try:
        # Row 0 of every raw export is a long-form description row, row 1 is the real header.
        df = pd.read_csv(path, skiprows=[0])
    except Exception:
        return None
    df = df[[c for c in SALES_COLUMNS if c in df.columns]].copy()
    if "Order ID" not in df.columns:
        return None
    # The raw export has trailing/blank rows with no Order ID and no order
    # detail (they contribute $0 and would otherwise inflate the "orders" count).
    df = df[df["Order ID"].notna()].copy()
    return df


def _derive_orders_from_item_export(path: str) -> Optional[pd.DataFrame]:
    """The item-level exports (sales_items_*.csv) actually contain a full
    order-level record too — it's the "parent" row above each item's detail
    rows (same Workflow ID, but with Item name blank). That row has real
    Order ID / date / status / dollar totals, just missing a Payment Mode
    column (that field isn't part of this export type). We extract those
    parent rows as genuine order-level data — this is REAL data already
    present in what was uploaded, not fabricated — so months where only an
    item-level export exists (e.g. April, May 2026) still get real order
    volume and sales figures instead of a gap."""
    try:
        raw = pd.read_csv(path)  # single header row (see load_item_catalog note)
    except Exception:
        return None
    if "Item name" not in raw.columns or "Order ID" not in raw.columns:
        return None
    parents = raw[raw["Item name"].isna() & raw["Order ID"].notna()].copy()
    if parents.empty:
        return None
    df = parents[[c for c in SALES_COLUMNS if c in parents.columns and c != "Payment Mode"]].copy()
    df["Payment Mode"] = pd.NA  # genuinely absent from this export type — left blank, not guessed
    return df


@st.cache_data
def load_sales() -> pd.DataFrame:
    order_frames = [f for f in (_load_raw_sales_export(p) for p in _files("sales_order_*.csv")) if f is not None]
    derived_frames = [f for f in (_derive_orders_from_item_export(p) for p in _files("sales_items_*.csv")) if f is not None]

    # Order matters here: proper order-level files go FIRST, derived-from-item
    # rows go SECOND. The dedup step below keeps the FIRST occurrence of each
    # (Order ID, Order date) pair, so a genuine order-level record always wins
    # over a derived one when the same real order happens to appear in both
    # sources (e.g. a boundary day covered by two different exports) — while
    # months with ONLY an item-level export (April, May 2026) still get their
    # real derived rows kept, since there's no order-level duplicate to lose to.
    frames = order_frames + derived_frames
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=SALES_COLUMNS)
    if df.empty:
        return df

    df["Order date"] = pd.to_datetime(df["Order date"], errors="coerce")
    df["Order ID"] = df["Order ID"].astype(str).str.lstrip("#")
    if "Payment Mode" in df.columns:
        df["Payment Mode"] = df["Payment Mode"].fillna("Unknown")
    for col in ["Sales (excl. tax)", "Subtotal", "Delivery Fee",
                "Total order (incl. tax)", "Marketplace Fee", "Tips", "Total payout "]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df.rename(columns={"Shop name": "Restaurant", "Total payout ": "Total payout"}, inplace=True)
    df["Restaurant"] = canonicalize_restaurant(df["Restaurant"].astype(str).str.strip())
    # Different monthly exports (and derived rows from item-level exports)
    # can describe the SAME real order — de-dupe on (Order ID, Order date,
    # Order status, Total order), keeping the FIRST occurrence. Order status
    # + amount MUST be part of the key: a refunded order legitimately has TWO
    # rows sharing the same Order ID and date (the original charge, then a
    # separate negative "Refund" row) — those are real, distinct rows, not
    # duplicates, and must both survive. Since order_frames were concatenated
    # before derived_frames above, a proper order-level record always wins
    # over a derived one when the same real order/status/amount appears in both.
    df = df.drop_duplicates(subset=["Order ID", "Order date", "Order status", "Total order (incl. tax)"], keep="first").reset_index(drop=True)

    df["Order hour"] = pd.to_datetime(df["Order confirmed time"], format="%H:%M", errors="coerce").dt.hour
    df["Order weekday"] = df["Order date"].dt.day_name()
    df["Period"] = df["Order date"].dt.to_period("M").astype(str)

    # Data-quality fix: a refunded order shows up as TWO rows — the original
    # "Completed" row and a separate "Refund" row with a negative amount and
    # the SAME Order ID. Dollar totals (sum) are correct as-is (the negative
    # refund nets out the original charge), but naively counting rows for
    # "number of orders" double-counts every refunded order. We flag the
    # refund row so order-count/volume metrics can exclude it while dollar
    # sums keep using every row.
    dup_id = df.duplicated(subset="Order ID", keep=False)
    df["Is refund line"] = dup_id & (df["Order status"] == "Refund")
    return df


@st.cache_data
def load_merged() -> pd.DataFrame:
    """Inner-join ratings and sales on Order ID (only orders that were rated).

    Note: 'Order ID' in these exports is a short 5-character code (not a full
    UUID), so a small number of unrelated orders can share the same code by
    coincidence. To keep the merge 1:1, we keep only the first sales record
    per Order ID before joining.
    """
    ratings = load_ratings()
    sales = load_sales()
    if ratings.empty or sales.empty:
        return pd.DataFrame()
    sales = sales.drop_duplicates(subset="Order ID", keep="first")
    merged = ratings.merge(sales, on="Order ID", how="inner", suffixes=("_rating", "_sale"))
    return merged


# ---------------------------------------------------------------------------
# Item catalog — every individual item line from the item-level payment
# exports (sales_items_*.csv), attributed to its branch and date. This is
# the real "what sells, where" dataset — much richer than the sparse review
# exports, since it covers every order, not just reviewed ones.
# ---------------------------------------------------------------------------
@st.cache_data
def load_item_catalog() -> pd.DataFrame:
    frames = []
    for path in _files("sales_items_*.csv"):
        try:
            # IMPORTANT: item-level exports have a single header row (unlike
            # the order-level sales_order_*.csv exports, which have a leading
            # description row before the real header) — do NOT skiprows here.
            pay = pd.read_csv(path)
        except Exception:
            continue
        needed = {"Item name", "Workflow ID", "Shop name", "Order ID"}
        if not needed.issubset(pay.columns):
            continue
        # Item-detail rows have blank Shop name / Order ID (only their parent
        # order-level row has them) but DO share the same Workflow ID, so we
        # forward-fill those two identifying fields within each order group.
        pay["Shop name"] = pay.groupby("Workflow ID")["Shop name"].ffill()
        pay["Order ID"] = pay.groupby("Workflow ID")["Order ID"].ffill()

        items = pay[pay["Item name"].notna()].copy()
        if items.empty:
            continue
        items["Final quantity"] = pd.to_numeric(items.get("Final quantity"), errors="coerce").fillna(1)
        items["Unit price"] = pd.to_numeric(items.get("Unit price"), errors="coerce")
        items["Revenue"] = items["Unit price"] * items["Final quantity"]
        items["Order date"] = pd.to_datetime(items.get("Order date"), errors="coerce")
        keep = items[["Shop name", "Order ID", "Workflow ID", "Item name", "Unit price",
                      "Final quantity", "Revenue", "Order date", "Order status"]].copy()
        frames.append(keep)

    if not frames:
        return pd.DataFrame()

    df = pd.concat(frames, ignore_index=True)
    df["Order ID"] = df["Order ID"].astype(str).str.lstrip("#")
    df["Item name"] = df["Item name"].astype(str).str.strip()
    df.rename(columns={"Shop name": "Restaurant"}, inplace=True)
    df["Restaurant"] = canonicalize_restaurant(df["Restaurant"].astype(str).str.strip())
    df["Period"] = df["Order date"].dt.to_period("M").astype(str)
    # Different monthly exports can overlap at boundary dates, so de-dupe on
    # the natural key (same order line shouldn't be counted twice).
    df = df.drop_duplicates(subset=["Order ID", "Item name", "Order date", "Unit price", "Final quantity"]).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# Menu item reviews (item-level ratings) — the sparse customer-review data,
# with average rating merged in per item from load_item_catalog() where an
# item name matches, so the Menu Items tab can show ratings AND real sales
# volume side by side wherever both exist.
# ---------------------------------------------------------------------------
@st.cache_data
def load_menu_items() -> pd.DataFrame:
    frames = []
    for path in _files("menu_item_reviews*.csv"):
        try:
            frames.append(pd.read_csv(path))
        except Exception:
            continue
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if df.empty:
        return df
    df = df.drop_duplicates().reset_index(drop=True)
    df["Date ordered"] = pd.to_datetime(df["Date ordered"], errors="coerce")
    df["Rating value"] = pd.to_numeric(df["Rating value"], errors="coerce")
    df["Item price"] = pd.to_numeric(df["Item price"], errors="coerce")
    df["Order ID"] = df["Order ID"].astype(str).str.lstrip("#")
    df["Restaurant"] = canonicalize_restaurant(df["Restaurant"].astype(str).str.strip())
    df["Item name"] = df["Item name"].astype(str).str.strip()
    df["Period"] = df["Date ordered"].dt.to_period("M").astype(str)

    catalog = load_item_catalog()
    if not catalog.empty:
        item_perf = catalog.groupby("Item name").agg(units_sold=("Final quantity", "sum"), revenue=("Revenue", "sum")).reset_index()
        df = df.merge(item_perf, on="Item name", how="left")
    return df


# ---------------------------------------------------------------------------
# Order history (operational / delivery-time performance)
# ---------------------------------------------------------------------------
@st.cache_data
def load_order_history() -> pd.DataFrame:
    frames = []
    for path in _files("order_history*.csv"):
        try:
            frames.append(pd.read_csv(path))
        except Exception:
            continue
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if df.empty:
        return df
    df = df.drop_duplicates().reset_index(drop=True)
    df["Date ordered"] = pd.to_datetime(df["Date ordered"], errors="coerce")
    df["Order ID"] = df["Order ID"].astype(str).str.lstrip("#")
    for col in NUMERIC_ORDER_HISTORY_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["Restaurant"] = canonicalize_restaurant(df["Restaurant"].astype(str).str.strip())
    df["Period"] = df["Date ordered"].dt.to_period("M").astype(str)
    return df


# ---------------------------------------------------------------------------
# Payout summary (weekly/monthly payout per branch) — merges any number of
# payout_summary_*.csv, giving near-continuous payout history.
# ---------------------------------------------------------------------------
@st.cache_data
def load_payout_summary() -> pd.DataFrame:
    frames = []
    for path in _files("payout_summary_*.csv"):
        try:
            raw = pd.read_csv(path)
        except Exception:
            continue
        # Single header row (no leading description row); strip a stray BOM
        # character pandas can leave attached to the first column name.
        raw.columns = [c.replace("\ufeff", "") if isinstance(c, str) else c for c in raw.columns]
        raw = raw[[c for c in PAYOUT_SUMMARY_COLUMNS if c in raw.columns]].copy()
        if "Shop name" not in raw.columns:
            continue
        frames.append(raw)

    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if df.empty:
        return df

    df["Payout date"] = pd.to_datetime(df["Payout date"], errors="coerce")
    for col in ["Order Count", "Sales (excl. tax)", "Subtotal", "Delivery Fee",
                "Total order (incl. tax)", "Marketplace Fee", "Tips", "Total payout "]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df.rename(columns={"Shop name": "Restaurant", "Total payout ": "Total payout"}, inplace=True)
    df["Restaurant"] = canonicalize_restaurant(df["Restaurant"].astype(str).str.strip())
    # Overlapping windows (e.g. "Dec 15-Jan 15" vs "Dec 1-31") can list the
    # same payout batch twice — de-dupe on the natural key.
    dedup_cols = [c for c in ["Restaurant", "Payout date", "Total payout", "Order Count"] if c in df.columns]
    df = df.drop_duplicates(subset=dedup_cols).reset_index(drop=True)
    df["Period"] = df["Payout date"].dt.to_period("M").astype(str)
    return df


# ---------------------------------------------------------------------------
# Month-over-month comparison helpers (used by the Trends tab and the KPI
# delta badges throughout the app)
# ---------------------------------------------------------------------------
def primary_orders(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Sales rows with refund line items excluded — use this whenever you're
    counting/plotting ORDER VOLUME (order counts, rush-hour patterns, "how
    many orders" KPIs). Use the full sales_df (unfiltered) whenever you're
    summing DOLLAR AMOUNTS, since the refund row's negative amount is what
    correctly nets a refunded order's revenue down to zero."""
    if sales_df is None or sales_df.empty or "Is refund line" not in sales_df.columns:
        return sales_df
    return sales_df[~sales_df["Is refund line"]]


def available_periods(*dfs) -> list:
    """Sorted list of 'YYYY-MM' periods seen across one or more dataframes
    that have a 'Period' column."""
    periods = set()
    for df in dfs:
        if df is not None and not df.empty and "Period" in df.columns:
            periods |= set(df["Period"].dropna().unique())
    return sorted(periods)


def period_over_period_delta(current: float, previous: float):
    """Return (delta_value, pct_string) for a KPI badge, or (None, None) if
    there's nothing meaningful to compare against."""
    if previous is None or pd.isna(previous) or previous == 0 or current is None or pd.isna(current):
        return None, None
    pct = (current - previous) / abs(previous) * 100
    return current - previous, f"{pct:+.1f}%"


def previous_equal_window(start: pd.Timestamp, end: pd.Timestamp):
    """Given a selected [start, end] date range, return the immediately
    preceding window of the same length, for 'vs previous period' KPI deltas."""
    span = end - start
    prev_end = start - pd.Timedelta(days=1)
    prev_start = prev_end - span
    return prev_start, prev_end


# ---------------------------------------------------------------------------
# A compact, LLM-friendly text summary of the currently filtered data,
# used to ground the AI assistant's answers without shipping raw rows.
# ---------------------------------------------------------------------------
def build_data_context(ratings_df, sales_df, item_catalog_df, ops_df, payout_df, sel_labels) -> str:
    lines = [f"Branches currently selected: {', '.join(sel_labels) if sel_labels else 'none'}."]

    if len(ratings_df):
        lines.append(
            f"RATINGS: {len(ratings_df):,} ratings, avg {ratings_df['Rating value'].mean():.2f}★, "
            f"{(ratings_df['Rating value'] <= 3).mean()*100:.1f}% are 3★ or below."
        )
        by_rest = ratings_df.groupby("Restaurant")["Rating value"].mean().sort_values()
        lines.append("Avg rating by branch (lowest first): " +
                      "; ".join(f"{branch_label(r)}={v:.2f}" for r, v in by_rest.items()))
        bad_comments = ratings_df[(ratings_df["Rating value"] <= 3) & ratings_df["Comment"].notna()]
        if len(bad_comments):
            samples = bad_comments["Comment"].astype(str).head(8).tolist()
            lines.append("Sample low-rating comments: " + " | ".join(samples))

    if len(sales_df):
        order_vol = primary_orders(sales_df)
        refund_count = int(sales_df["Is refund line"].sum()) if "Is refund line" in sales_df.columns else 0
        lines.append(
            f"SALES: {len(order_vol):,} unique orders, total net sales ${sales_df['Total order (incl. tax)'].sum():,.0f}, "
            f"total payout ${sales_df['Total payout'].sum():,.0f}, "
            f"avg order value ${sales_df['Total order (incl. tax)'].sum()/max(len(order_vol),1):,.2f}"
            + (f" ({refund_count} of those orders were later refunded, already netted into the sales figure)." if refund_count else ".")
        )
        by_rest = sales_df.groupby("Restaurant")["Total order (incl. tax)"].sum().sort_values(ascending=False)
        lines.append("Total sales by branch: " +
                      "; ".join(f"{branch_label(r)}=${v:,.0f}" for r, v in by_rest.items()))
        status_counts = sales_df["Order status"].value_counts()
        lines.append("Order status breakdown: " + "; ".join(f"{k}={v}" for k, v in status_counts.items()))

        if "Period" in sales_df.columns and sales_df["Period"].nunique() > 1:
            monthly = sales_df.groupby("Period")["Total order (incl. tax)"].sum().sort_index()
            lines.append("Monthly sales trend: " + "; ".join(f"{p}=${v:,.0f}" for p, v in monthly.items()))

    if len(item_catalog_df) and "Item name" in item_catalog_df.columns:
        top_qty = item_catalog_df.groupby("Item name")["Final quantity"].sum().sort_values(ascending=False).head(10)
        lines.append("MENU — top-selling items overall (units sold): " +
                      "; ".join(f"{i}={int(v):,}" for i, v in top_qty.items()))
        top_rev = item_catalog_df.groupby("Item name")["Revenue"].sum().sort_values(ascending=False).head(8)
        lines.append("Top items by revenue: " + "; ".join(f"{i}=${v:,.0f}" for i, v in top_rev.items()))
        per_branch_top = []
        for rest, g in item_catalog_df.groupby("Restaurant"):
            by_item = g.groupby("Item name")["Final quantity"].sum()
            per_branch_top.append(f"{branch_label(rest)}: {by_item.idxmax()} ({int(by_item.max())} sold)")
        lines.append("Best-selling item PER BRANCH: " + "; ".join(per_branch_top))

    if len(ops_df):
        lines.append(
            f"DELIVERY OPS: avg total delivery time {ops_df['Total delivery time'].mean():.1f} min, "
            f"avg prep time {ops_df['Original prep time'].mean():.1f} min, "
            f"avg courier wait at restaurant {ops_df['Courier waiting time (restaurant)'].mean():.1f} min, "
            f"cancellation rate {(ops_df['Order status'].astype(str).str.lower()=='cancelled').mean()*100:.1f}%."
        )
        by_rest = ops_df.groupby("Restaurant")["Total delivery time"].mean().sort_values(ascending=False)
        lines.append("Avg delivery time by branch (slowest first): " +
                      "; ".join(f"{branch_label(r)}={v:.1f}min" for r, v in by_rest.items()))

    if len(payout_df):
        lines.append(
            f"PAYOUT HISTORY: {len(payout_df):,} payout records, "
            f"total payout in this export ${payout_df['Total payout'].sum():,.0f}."
        )
        if "Period" in payout_df.columns and payout_df["Period"].nunique() > 1:
            monthly = payout_df.groupby("Period")["Total payout"].sum().sort_index()
            lines.append("Monthly payout trend: " + "; ".join(f"{p}=${v:,.0f}" for p, v in monthly.items()))

    return "\n".join(lines)
