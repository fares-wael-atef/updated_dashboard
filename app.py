"""
Ali Baba's Shawarma - Restaurant Performance Dashboard
Run locally with:  streamlit run app.py
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils import (
    load_ratings, load_sales, load_merged, load_menu_items, load_item_catalog,
    load_order_history, load_payout_summary,
    branch_label, build_branch_maps, build_data_context,
    available_periods, period_over_period_delta, previous_equal_window,
    primary_orders as utils_primary_orders,
)
import chatbot

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Ali Baba's Shawarma - Dashboard",
    page_icon="🥙",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Hardcoded users (only these 2 accounts may log in)
# ---------------------------------------------------------------------------
USERS = {
    "wael atef": "0000",
    "mohamed el behiry": "0000",
}


def check_login(username: str, password: str) -> bool:
    return USERS.get(username.strip().lower()) == password.strip()


# ---------------------------------------------------------------------------
# Theme system
# ---------------------------------------------------------------------------
THEMES = {
    "dark": {
        "bg": "#15130F", "bg2": "#1D1A15", "card": "#26221B", "card_border": "#3C3527",
        "text": "#F5EFE3", "text_dim": "#B6AB96", "gold": "#E3A712", "green": "#3E8E7E",
        "red": "#D1552C", "plotly": "plotly_dark", "grid": "#3C3527",
    },
}

BRANCH_COLORWAY = ["#E3A712", "#3E8E7E", "#D1552C", "#6F8FBF", "#B168C4", "#7DB33E", "#C4507A", "#4FA6C9"]


def inject_css(mode: str):
    t = THEMES[mode]
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Work+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');

        html, body, [class*="css"] {{ font-family: 'Work Sans', sans-serif !important; font-size: 18px !important; }}

        :root, .stApp {{
            --background-color: {t['bg']};
            --secondary-background-color: {t['card']};
            --text-color: {t['text']};
            --primary-color: {t['gold']};
        }}
        .stApp {{ background: {t['bg']} !important; color: {t['text']} !important; }}

        section[data-testid="stSidebar"] {{ background: {t['bg2']} !important; border-right: 1px solid {t['card_border']}; }}
        section[data-testid="stSidebar"] * {{ color: {t['text']} !important; }}

        [data-baseweb="select"] > div, [data-baseweb="base-input"], div[data-baseweb="input"] > div {{
            background: {t['card']} !important; border-color: {t['card_border']} !important; color: {t['text']} !important;
        }}
        [data-baseweb="select"] input, [data-baseweb="input"] input {{ color: {t['text']} !important; }}
        [data-baseweb="select"] svg {{ fill: {t['text_dim']} !important; }}

        [data-baseweb="popover"] [data-baseweb="menu"], ul[data-baseweb="menu"] {{
            background: {t['card']} !important; border: 1px solid {t['card_border']} !important;
        }}
        li[role="option"] {{ background: {t['card']} !important; color: {t['text']} !important; }}
        li[role="option"]:hover, li[aria-selected="true"] {{ background: {t['bg2']} !important; }}

        [data-testid="stDateInput"] input {{ background: {t['card']} !important; color: {t['text']} !important; border: 1px solid {t['card_border']} !important; }}
        [data-baseweb="calendar"], [data-baseweb="datepicker"] {{ background: {t['card']} !important; color: {t['text']} !important; }}
        [data-baseweb="calendar"] div {{ color: {t['text']} !important; }}

        h1, h2, h3, h4 {{ font-family: 'Oswald', sans-serif !important; letter-spacing: 0.02em; color: {t['text']} !important; }}
        h1 {{ font-size: 2.6rem !important; text-transform: uppercase; }}
        h2, .stTabs h2 {{ font-size: 1.7rem !important; }}
        h3 {{ font-size: 1.35rem !important; }}

        p, span, label, div {{ color: {t['text']}; }}
        .stCaption, [data-testid="stCaptionContainer"] {{ font-size: 1rem !important; color: {t['text_dim']} !important; }}

        button[data-baseweb="tab"] {{
            font-family: 'Oswald', sans-serif !important; font-size: 1.05rem !important; font-weight: 600 !important;
            color: {t['text_dim']} !important; padding: 14px 16px !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{ color: {t['gold']} !important; border-bottom: 3px solid {t['gold']} !important; }}
        div[data-baseweb="tab-highlight"] {{ background-color: {t['gold']} !important; }}

        .stButton > button, .stDownloadButton > button {{
            font-family: 'Work Sans', sans-serif !important; font-weight: 600; border-radius: 10px;
            border: 1px solid {t['card_border']}; background: {t['card']}; color: {t['text']} !important; font-size: 1rem !important;
        }}
        .stButton > button:hover {{ border-color: {t['gold']}; color: {t['gold']} !important; }}

        span[data-baseweb="tag"] {{
            background-color: {t['gold']} !important; color: #15130F !important; font-weight: 600 !important;
            border-radius: 6px !important; max-width: none !important; height: auto !important;
        }}
        span[data-baseweb="tag"] span {{ white-space: normal !important; overflow: visible !important; text-overflow: unset !important; max-width: none !important; }}
        .stMultiSelect [data-baseweb="select"] {{ font-size: 1rem !important; }}

        details {{ background: {t['card']} !important; border: 1px solid {t['card_border']} !important; border-radius: 12px !important; }}
        summary {{ font-family: 'Oswald', sans-serif !important; font-size: 1.05rem !important; color: {t['text']} !important; }}
        summary svg, [data-testid="stExpanderToggleIcon"], [data-testid="stIconMaterial"] {{ fill: {t['text']} !important; color: {t['text']} !important; }}

        [data-testid="stDataFrame"] {{ font-size: 0.95rem !important; }}

        .kpi-row {{ display: flex; gap: 16px; flex-wrap: wrap; margin: 6px 0 22px 0; }}
        .kpi-card {{
            flex: 1 1 200px; background: {t['card']}; border: 1px solid {t['card_border']}; border-left: 5px solid {t['gold']};
            border-radius: 12px; padding: 18px 20px; transition: transform 0.15s ease, box-shadow 0.15s ease;
        }}
        .kpi-card:hover {{ transform: translateY(-3px); box-shadow: 0 8px 24px rgba(0,0,0,0.18); }}
        .kpi-card.green {{ border-left-color: {t['green']}; }}
        .kpi-card.red {{ border-left-color: {t['red']}; }}
        .kpi-label {{ font-family: 'Work Sans', sans-serif; font-size: 0.95rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: {t['text_dim']}; margin-bottom: 6px; }}
        .kpi-value {{ font-family: 'JetBrains Mono', monospace; font-size: 2.15rem; font-weight: 700; color: {t['text']}; }}
        .kpi-delta {{ font-family: 'Work Sans', sans-serif; font-size: 0.95rem; font-weight: 600; margin-top: 4px; }}
        .kpi-delta.up {{ color: {t['green']}; }}
        .kpi-delta.down {{ color: {t['red']}; }}

        .section-tag {{
            display: inline-block; font-family: 'Oswald', sans-serif; font-size: 0.9rem; font-weight: 600; letter-spacing: 0.08em;
            text-transform: uppercase; color: {t['bg']}; background: {t['gold']}; padding: 4px 12px; border-radius: 999px; margin: 4px 0 14px 0;
        }}

        [data-testid="stMetricValue"] {{ font-size: 2rem !important; }}
        [data-testid="stChatInput"] textarea {{ background: {t['card']} !important; color: {t['text']} !important; }}

        .insight-card {{
            background: {t['card']}; border: 1px solid {t['card_border']}; border-radius: 12px; padding: 16px 20px;
            margin-bottom: 10px; border-left: 4px solid {t['gold']};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def kpi_row(items):
    """items: list of dicts {label, value, cls, delta_text (optional), delta_dir ('up'/'down'/None)}"""
    html = '<div class="kpi-row">'
    for it in items:
        label, value, cls = it["label"], it["value"], it.get("cls", "")
        delta_html = ""
        if it.get("delta_text"):
            arrow = "▲" if it.get("delta_dir") == "up" else ("▼" if it.get("delta_dir") == "down" else "→")
            delta_html = f'<div class="kpi-delta {it.get("delta_dir","")}">{arrow} {it["delta_text"]} vs prev. period</div>'
        html += f'<div class="kpi-card {cls}"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div>{delta_html}</div>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def section_tag(text):
    st.markdown(f'<span class="section-tag">{text}</span>', unsafe_allow_html=True)


def no_data_guard(fdf) -> bool:
    if fdf.empty:
        st.warning(
            "⚠️ No data matches the current filters. Pick at least one restaurant "
            "in the sidebar (or widen the date range) to see this tab.", icon="⚠️",
        )
        return True
    return False


def fmt_hour(h) -> str:
    if pd.isna(h):
        return "–"
    h = int(h)
    period = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12} {period}"


def style_fig(fig, mode):
    t = THEMES[mode]
    fig.update_layout(
        template=t["plotly"], paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Work Sans, sans-serif", size=15, color=t["text"]),
        title_font=dict(family="Oswald, sans-serif", size=19, color=t["text"]),
        legend=dict(font=dict(size=13, color=t["text"])),
        margin=dict(t=60, l=10, r=10, b=10),
        hoverlabel=dict(font_size=14, font_family="Work Sans, sans-serif", bgcolor=t["card"], font_color=t["text"]),
    )
    fig.update_xaxes(gridcolor=t["grid"], zerolinecolor=t["grid"], linecolor=t["grid"],
                      tickfont=dict(color=t["text"], size=13), title_font=dict(color=t["text_dim"], size=14))
    fig.update_yaxes(gridcolor=t["grid"], zerolinecolor=t["grid"], linecolor=t["grid"],
                      tickfont=dict(color=t["text"], size=13), title_font=dict(color=t["text_dim"], size=14))
    fig.update_traces(selector=dict(type="pie"), textfont=dict(color=t["text"], size=13))
    return fig


def month_label(period_str: str) -> str:
    try:
        return pd.Period(period_str, freq="M").strftime("%b %Y")
    except Exception:
        return period_str


def reindex_daily_gaps(daily_df: pd.DataFrame, date_col: str, value_col: str) -> pd.DataFrame:
    """Fill in every missing calendar day between the series' own min and max
    date with NaN, so a line/area chart shows an honest visual break where
    data is genuinely missing (e.g. a month with no exports) instead of
    silently connecting a straight line across the gap as if it were a real
    trend. Only fills gaps INSIDE the data's own date range — it doesn't
    invent data before the first or after the last real point."""
    if daily_df.empty:
        return daily_df
    full_idx = pd.date_range(daily_df[date_col].min(), daily_df[date_col].max(), freq="D")
    out = daily_df.set_index(date_col).reindex(full_idx)
    out.index.name = date_col
    return out.reset_index()


def reindex_monthly_gaps(monthly_df: pd.DataFrame, period_col: str, value_cols) -> pd.DataFrame:
    """Same idea as reindex_daily_gaps but for monthly ('YYYY-MM') series —
    used by the Trends tab's branch-comparison line chart so two branches
    with different coverage months don't get falsely connected across a
    month neither has data for."""
    if monthly_df.empty:
        return monthly_df
    if isinstance(value_cols, str):
        value_cols = [value_cols]
    periods = pd.PeriodIndex(monthly_df[period_col], freq="M")
    full_range = pd.period_range(periods.min(), periods.max(), freq="M")
    out = monthly_df.set_index(periods).reindex(full_range)
    out[period_col] = [str(p) for p in full_range]
    return out.reset_index(drop=True)


def fill_short_gaps_with_zero(daily_df: pd.DataFrame, value_col: str, max_gap_days: int = 3) -> pd.DataFrame:
    """After reindex_daily_gaps, a short run of missing days (a few days with
    genuinely zero orders) is filled with 0 — a real, meaningful value for a
    dollar/count series. A LONG run (an entire month with no export at all)
    is left as NaN so the chart still shows an honest break instead of
    implying near-zero sales for a period we simply have no data for."""
    s = daily_df[value_col]
    is_na = s.isna()
    if not is_na.any():
        return daily_df
    run_id = (is_na != is_na.shift()).cumsum()
    run_len = is_na.groupby(run_id).transform("sum")
    fillable = is_na & (run_len <= max_gap_days)
    daily_df = daily_df.copy()
    daily_df.loc[fillable, value_col] = 0
    return daily_df


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
def login_screen():
    inject_css("dark")
    st.title("🥙 Ali Baba's Shawarma — Dashboard Login")
    st.caption("Restricted access. Please sign in to continue.")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")
    if submitted:
        if check_login(username, password):
            st.session_state["authenticated"] = True
            st.session_state["user"] = username.strip().title()
            st.rerun()
        else:
            st.error("Invalid username or password.")


def sidebar_header_and_theme():
    with st.sidebar:
        st.markdown(f"**Logged in as:** {st.session_state.get('user', '')}")
        if st.button("Log out", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        st.divider()
    return "dark"


# ---------------------------------------------------------------------------
# Global (shared) filters
# ---------------------------------------------------------------------------
def global_filters(ratings_df, sales_df, menu_df, ops_df, payout_df):
    label_to_fulls, full_to_label, all_labels = build_branch_maps(
        ratings_df["Restaurant"] if "Restaurant" in ratings_df.columns else None,
        sales_df["Restaurant"] if "Restaurant" in sales_df.columns else None,
        menu_df["Restaurant"] if "Restaurant" in menu_df.columns else None,
        ops_df["Restaurant"] if "Restaurant" in ops_df.columns else None,
        payout_df["Restaurant"] if "Restaurant" in payout_df.columns else None,
    )

    with st.sidebar:
        st.subheader("🔎 Filters")
        sel_labels = st.multiselect("Restaurant", all_labels, default=all_labels,
                                     help="Branch names only — applies to every tab")
        if not sel_labels:
            st.warning("No restaurant selected — every tab will be empty until you pick at least one.")

        candidate_dates = [d for d in [
            ratings_df["Date ordered"].min() if len(ratings_df) else None,
            sales_df["Order date"].min() if len(sales_df) else None,
        ] if pd.notna(d)]
        candidate_max = [d for d in [
            ratings_df["Date ordered"].max() if len(ratings_df) else None,
            sales_df["Order date"].max() if len(sales_df) else None,
        ] if pd.notna(d)]
        min_d = min(candidate_dates) if candidate_dates else pd.Timestamp("2025-01-01")
        max_d = max(candidate_max) if candidate_max else pd.Timestamp.today()
        date_range = st.date_input("Date range", (min_d, max_d), min_value=min_d, max_value=max_d)

        if st.button("↺ Reset filters", use_container_width=True):
            st.rerun()

        st.divider()
        st.caption("Extra filters (fulfilment, channel, order status, payment) live inside each tab, under **⚙️ More filters**.")

    sel_full = [full for label in sel_labels for full in label_to_fulls.get(label, [])]

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    else:
        start, end = pd.to_datetime(min_d), pd.to_datetime(max_d)

    return sel_full, sel_labels, start, end


def order_lookup_sidebar():
    with st.sidebar:
        st.divider()
        st.subheader("🔍 Order lookup")
        query = st.text_input("Order ID", placeholder="e.g. 0B8F1", key="order_lookup_query",
                               help="Looks up this order across ratings, sales, and delivery-ops data.")
    return query.strip()


def render_order_lookup(query, ratings_df, sales_df, ops_df):
    if not query:
        return
    q = query.lstrip("#").upper()
    section_tag(f'Order lookup — "{q}"')
    found = False
    for label, df in [("💰 Sales / payout record", sales_df), ("⭐ Rating record", ratings_df), ("🚴 Delivery ops record", ops_df)]:
        if df is None or df.empty or "Order ID" not in df.columns:
            continue
        match = df[df["Order ID"].astype(str).str.upper() == q]
        if len(match):
            found = True
            st.markdown(f"**{label}**")
            show = match.copy()
            if "Restaurant" in show.columns:
                show["Restaurant"] = show["Restaurant"].map(branch_label)
            st.dataframe(show, use_container_width=True, hide_index=True)
    if not found:
        st.info(f'No records found for Order ID "{q}" in the currently loaded data.')
    st.divider()


# ---------------------------------------------------------------------------
# Ratings dashboard
# ---------------------------------------------------------------------------
def ratings_tab(df, sel_restaurants, start, end, mode):
    mask = df["Restaurant"].isin(sel_restaurants) & df["Date ordered"].between(start, end)
    base = df[mask]

    with st.expander("⚙️ More filters (fulfilment type · order channel)"):
        fulfilment_opts = sorted(base["Fulfilment Type"].dropna().unique())
        sel_fulfilment = st.multiselect("Fulfilment type", fulfilment_opts, default=fulfilment_opts, key="r_fulfil")
        channel_opts = sorted(base["Order Channel"].dropna().unique()) if "Order Channel" in base.columns else []
        sel_channel = st.multiselect("Order channel", channel_opts, default=channel_opts, key="r_chan")

    fdf = base[base["Fulfilment Type"].isin(sel_fulfilment)]
    if channel_opts:
        fdf = fdf[fdf["Order Channel"].isin(sel_channel)]
    if no_data_guard(fdf):
        return

    # vs previous equal-length period
    prev_start, prev_end = previous_equal_window(start, end)
    prev = df[df["Restaurant"].isin(sel_restaurants) & df["Date ordered"].between(prev_start, prev_end)]
    avg_delta, avg_pct = period_over_period_delta(fdf["Rating value"].mean(), prev["Rating value"].mean() if len(prev) else None)
    cnt_delta, cnt_pct = period_over_period_delta(len(fdf), len(prev) if len(prev) else None)

    section_tag("Ratings overview")
    pct5 = (fdf["Rating value"] == 5).mean() * 100 if len(fdf) else 0
    pct_low = (fdf["Rating value"] <= 3).mean() * 100 if len(fdf) else 0
    kpi_row([
        {"label": "Total ratings", "value": f"{len(fdf):,}", "cls": "",
         "delta_text": cnt_pct, "delta_dir": "up" if (cnt_delta or 0) >= 0 else "down"},
        {"label": "Average rating", "value": f"{fdf['Rating value'].mean():.2f} ★" if len(fdf) else "–", "cls": "green",
         "delta_text": avg_pct, "delta_dir": "up" if (avg_delta or 0) >= 0 else "down"},
        {"label": "5-star share", "value": f"{pct5:.1f}%", "cls": "green"},
        {"label": "3★ or below", "value": f"{pct_low:.1f}%", "cls": "red"},
    ])

    col1, col2 = st.columns(2)
    with col1:
        dist = fdf["Rating value"].value_counts().sort_index()
        fig = px.bar(x=dist.index, y=dist.values, labels={"x": "Rating value", "y": "Count"},
                     title="Rating distribution", color=dist.index,
                     color_continuous_scale=[THEMES[mode]["red"], THEMES[mode]["gold"], THEMES[mode]["green"]])
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)
    with col2:
        by_rest = fdf.groupby("Restaurant")["Rating value"].mean().sort_values()
        fig = px.bar(x=by_rest.values, y=[branch_label(r) for r in by_rest.index], orientation="h",
                     labels={"x": "Average rating", "y": ""}, title="Average rating by restaurant")
        fig.update_traces(marker_color=THEMES[mode]["gold"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    trend = fdf.groupby(fdf["Date ordered"].dt.floor("D"))["Rating value"].mean().reset_index()
    trend = reindex_daily_gaps(trend, "Date ordered", "Rating value")
    fig = px.area(trend, x="Date ordered", y="Rating value", markers=True, title="Average rating over time")
    fig.update_traces(line_color=THEMES[mode]["gold"], fillcolor=THEMES[mode]["gold"], opacity=0.85, connectgaps=False)
    if trend["Rating value"].isna().any():
        fig.add_annotation(text="Gaps = no ratings recorded for that period (not zero)", showarrow=False,
                            xref="paper", yref="paper", x=0.5, y=-0.18, font=dict(size=11, color=THEMES[mode]["text_dim"]))
    st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    with st.expander("📄 View / download filtered ratings data"):
        st.dataframe(fdf, use_container_width=True)
        st.download_button("Download CSV", fdf.to_csv(index=False), "filtered_ratings.csv")


# ---------------------------------------------------------------------------
# Sales / payout dashboard
# ---------------------------------------------------------------------------
def sales_tab(df, sel_restaurants, start, end, mode):
    mask = df["Restaurant"].isin(sel_restaurants) & df["Order date"].between(start, end)
    base = df[mask]

    with st.expander("⚙️ More filters (order status · payment mode)"):
        status_opts = sorted(base["Order status"].dropna().unique())
        sel_status = st.multiselect("Order status", status_opts, default=status_opts, key="s_status")
        payment_opts = sorted(base["Payment Mode"].dropna().unique())
        sel_payment = st.multiselect("Payment mode", payment_opts, default=payment_opts, key="s_pay")

    fdf = base[base["Order status"].isin(sel_status) & base["Payment Mode"].isin(sel_payment)]
    if no_data_guard(fdf):
        return

    # Order COUNTS use unique orders (a refund shows up as a 2nd row for the
    # same Order ID, which would otherwise double-count that order); dollar
    # SUMS keep every row since the refund's negative amount is what nets
    # the revenue down correctly.
    fdf_orders = utils_primary_orders(fdf)

    prev_start, prev_end = previous_equal_window(start, end)
    prev = df[df["Restaurant"].isin(sel_restaurants) & df["Order date"].between(prev_start, prev_end)]
    prev_orders = utils_primary_orders(prev)
    sales_delta, sales_pct = period_over_period_delta(
        fdf["Total order (incl. tax)"].sum(), prev["Total order (incl. tax)"].sum() if len(prev) else None)
    orders_delta, orders_pct = period_over_period_delta(len(fdf_orders), len(prev_orders) if len(prev) else None)
    payout_delta, payout_pct = period_over_period_delta(
        fdf["Total payout"].sum(), prev["Total payout"].sum() if len(prev) else None)

    section_tag("Sales & payout overview")
    avg_order = fdf["Total order (incl. tax)"].sum() / len(fdf_orders) if len(fdf_orders) else 0
    kpi_row([
        {"label": "Total orders", "value": f"{len(fdf_orders):,}", "cls": "",
         "delta_text": orders_pct, "delta_dir": "up" if (orders_delta or 0) >= 0 else "down"},
        {"label": "Total sales (incl. tax)", "value": f"${fdf['Total order (incl. tax)'].sum():,.0f}", "cls": "green",
         "delta_text": sales_pct, "delta_dir": "up" if (sales_delta or 0) >= 0 else "down"},
        {"label": "Total payout", "value": f"${fdf['Total payout'].sum():,.0f}", "cls": "green",
         "delta_text": payout_pct, "delta_dir": "up" if (payout_delta or 0) >= 0 else "down"},
        {"label": "Avg order value", "value": f"${avg_order:,.2f}", "cls": ""},
    ])
    if not len(prev):
        st.caption("ℹ️ No data in the equivalent prior period to compare against yet — deltas will appear once more history is available for that window.")

    col1, col2 = st.columns(2)
    with col1:
        by_rest = fdf.groupby("Restaurant")["Total order (incl. tax)"].sum().sort_values()
        fig = px.bar(x=by_rest.values, y=[branch_label(r) for r in by_rest.index], orientation="h",
                     labels={"x": "Total sales ($)", "y": ""}, title="Sales by restaurant")
        fig.update_traces(marker_color=THEMES[mode]["green"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)
    with col2:
        status_counts = fdf["Order status"].value_counts()
        fig = px.pie(values=status_counts.values, names=status_counts.index, title="Order status breakdown", hole=0.45,
                     color_discrete_sequence=[THEMES[mode]["gold"], THEMES[mode]["green"], THEMES[mode]["red"], THEMES[mode]["text_dim"]])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    trend = fdf.groupby(fdf["Order date"].dt.floor("D"))["Total order (incl. tax)"].sum().reset_index()
    trend = reindex_daily_gaps(trend, "Order date", "Total order (incl. tax)")
    trend = fill_short_gaps_with_zero(trend, "Total order (incl. tax)")
    fig = px.area(trend, x="Order date", y="Total order (incl. tax)", markers=True, title="Daily sales over time")
    fig.update_traces(line_color=THEMES[mode]["green"], fillcolor=THEMES[mode]["green"], opacity=0.8, connectgaps=False)
    if trend["Total order (incl. tax)"].isna().any():
        fig.add_annotation(text="Gaps = no export data for that stretch (not zero sales)", showarrow=False,
                            xref="paper", yref="paper", x=0.5, y=-0.18, font=dict(size=11, color=THEMES[mode]["text_dim"]))
    st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    with st.expander("📄 View / download filtered sales data"):
        st.dataframe(fdf, use_container_width=True)
        st.download_button("Download CSV", fdf.to_csv(index=False), "filtered_sales.csv")


# ---------------------------------------------------------------------------
# Merged insights
# ---------------------------------------------------------------------------
def merged_tab(sel_restaurants, start, end, mode):
    mdf = load_merged()
    ratings_total = load_ratings()["Order ID"].nunique() if len(load_ratings()) else 0

    section_tag("Merged insights")
    st.caption(f"{len(mdf):,} rated orders were matched to a sales record out of {ratings_total:,} rated orders total.")

    if mdf.empty:
        st.info("No overlapping records found.")
        return

    mask = mdf["Restaurant_rating"].isin(sel_restaurants) & mdf["Date ordered"].between(start, end)
    fdf = mdf[mask]
    if no_data_guard(fdf):
        return

    corr = fdf["Rating value"].corr(fdf["Total order (incl. tax)"])
    kpi_row([
        {"label": "Matched rated orders", "value": f"{len(fdf):,}", "cls": ""},
        {"label": "Avg order value (rated)", "value": f"${fdf['Total order (incl. tax)'].mean():,.2f}" if len(fdf) else "–", "cls": "green"},
        {"label": "Rating ↔ order value corr.", "value": f"{corr:.2f}" if pd.notna(corr) else "–", "cls": ""},
    ])

    col1, col2 = st.columns(2)
    with col1:
        fig = px.scatter(fdf, x="Total order (incl. tax)", y="Rating value",
                          color=fdf["Restaurant_rating"].map(branch_label),
                          title="Order value vs rating", hover_data=["Order ID"], labels={"color": "Restaurant"})
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)
    with col2:
        by_rating = fdf.groupby("Rating value")["Total order (incl. tax)"].mean().reset_index()
        fig = px.bar(by_rating, x="Rating value", y="Total order (incl. tax)", title="Average order value by rating")
        fig.update_traces(marker_color=THEMES[mode]["gold"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    st.markdown("#### 🔻 Low-rated orders (3★ or below) worth investigating")
    low = fdf[fdf["Rating value"] <= 3][
        ["Restaurant_rating", "Order ID", "Order date", "Rating value", "Comment",
         "Total order (incl. tax)", "Order status", "Payment Mode"]
    ].sort_values("Rating value").rename(columns={"Restaurant_rating": "Restaurant"})
    low["Restaurant"] = low["Restaurant"].map(branch_label)
    st.dataframe(low, use_container_width=True)

    with st.expander("📄 View / download full merged data"):
        st.dataframe(fdf, use_container_width=True)
        st.download_button("Download CSV", fdf.to_csv(index=False), "merged_ratings_sales.csv")


# ---------------------------------------------------------------------------
# Rush hour
# ---------------------------------------------------------------------------
def rush_tab(sales_df, sel_restaurants, start, end, mode):
    mask = sales_df["Restaurant"].isin(sel_restaurants) & sales_df["Order date"].between(start, end)
    fdf = sales_df[mask]
    if no_data_guard(fdf):
        return
    # Rush-hour is about order VOLUME/staffing pressure, so exclude refund
    # line items — they're a financial adjustment on an existing order, not
    # a new order arriving at that hour.
    fdf = utils_primary_orders(fdf)
    if no_data_guard(fdf):
        return

    section_tag("Rush hour — order pressure by restaurant & time")
    st.caption("Based on each order's confirmed time. Use this to plan staffing around the busiest windows per location.")

    hourly = fdf.groupby("Order hour").size().reindex(range(24), fill_value=0)
    peak_hour = hourly.idxmax()
    nonzero = hourly[hourly > 0]
    quiet_hour = nonzero.idxmin() if len(nonzero) else None

    pivot = fdf.pivot_table(index="Restaurant", columns="Order hour", values="Order ID", aggfunc="count", fill_value=0).reindex(columns=range(24), fill_value=0)
    row_totals = pivot.sum(axis=1)
    peak_share = (pivot.max(axis=1) / row_totals.replace(0, pd.NA)).dropna()
    busiest_restaurant = peak_share.idxmax() if len(peak_share) else "–"
    busiest_restaurant_hour = pivot.loc[busiest_restaurant].idxmax() if len(peak_share) else None

    kpi_row([
        {"label": "Busiest hour overall", "value": fmt_hour(peak_hour), "cls": "red"},
        {"label": "Quietest hour", "value": fmt_hour(quiet_hour), "cls": "green"},
        {"label": "Sharpest single peak", "value": branch_label(busiest_restaurant) if busiest_restaurant != "–" else "–", "cls": ""},
        {"label": "...at", "value": fmt_hour(busiest_restaurant_hour) if busiest_restaurant_hour is not None else "–", "cls": "red"},
    ])

    pivot = pivot.loc[row_totals.sort_values(ascending=True).index]
    heat_labels = [fmt_hour(h) for h in pivot.columns]
    fig = px.imshow(pivot.values, x=heat_labels, y=[branch_label(r) for r in pivot.index], aspect="auto",
                     color_continuous_scale=["#FFF7E8" if mode == "light" else "#241F16", THEMES[mode]["gold"], THEMES[mode]["red"]],
                     labels=dict(x="Hour of day", y="", color="Orders"), title="Order volume — restaurant × hour of day")
    fig.update_traces(hovertemplate="%{y}<br>%{x}: %{z} orders<extra></extra>")
    fig = style_fig(fig, mode)
    fig.update_coloraxes(colorbar=dict(tickfont=dict(color=THEMES[mode]["text"]), title_font=dict(color=THEMES[mode]["text"])))
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns([3, 2])
    with col1:
        hourly_df = hourly.reset_index()
        hourly_df.columns = ["Hour", "Orders"]
        hourly_df["Label"] = hourly_df["Hour"].apply(fmt_hour)
        fig = px.bar(hourly_df, x="Label", y="Orders", title="Total orders by hour of day (all selected restaurants)")
        colors = [THEMES[mode]["red"] if h == peak_hour else THEMES[mode]["gold"] for h in hourly_df["Hour"]]
        fig.update_traces(marker_color=colors)
        fig.update_xaxes(categoryorder="array", categoryarray=hourly_df["Label"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)
    with col2:
        st.markdown("###### Peak hour by restaurant")
        peak_tbl = pd.DataFrame({
            "Restaurant": [branch_label(r) for r in pivot.index],
            "Peak hour": [fmt_hour(pivot.loc[r].idxmax()) for r in pivot.index],
            "Orders at peak": [int(pivot.loc[r].max()) for r in pivot.index],
        }).sort_values("Orders at peak", ascending=False).reset_index(drop=True)
        st.dataframe(peak_tbl, use_container_width=True, hide_index=True)

    with st.expander("📄 View / download filtered order-time data"):
        cols = ["Restaurant", "Order ID", "Order date", "Order confirmed time", "Order hour", "Order weekday", "Order status", "Total order (incl. tax)"]
        st.dataframe(fdf[cols], use_container_width=True)
        st.download_button("Download CSV", fdf[cols].to_csv(index=False), "rush_hour_data.csv")


# ---------------------------------------------------------------------------
# Menu items
# ---------------------------------------------------------------------------
def menu_items_tab(catalog_df, reviews_df, sel_restaurants, start, end, mode):
    if catalog_df.empty:
        st.info("No item-level sales data found. Drop a `sales_items_*.csv` file into `data/` to enable this tab.")
        return

    mask = catalog_df["Restaurant"].isin(sel_restaurants) & catalog_df["Order date"].between(start, end)
    fdf = catalog_df[mask]
    if no_data_guard(fdf):
        return

    section_tag("Menu item performance")
    st.caption("Every item line from your Uber Eats item-level exports — what actually sells, by quantity and revenue, per branch. Customer star ratings (where reviewed) are shown separately below, since review coverage is much smaller than order coverage.")

    top_item_name = fdf.groupby("Item name")["Final quantity"].sum().idxmax()
    top_item_qty = fdf.groupby("Item name")["Final quantity"].sum().max()
    kpi_row([
        {"label": "Item lines sold", "value": f"{fdf['Final quantity'].sum():,.0f}", "cls": ""},
        {"label": "Item revenue", "value": f"${fdf['Revenue'].sum():,.0f}", "cls": "green"},
        {"label": "Distinct items sold", "value": f"{fdf['Item name'].nunique():,}", "cls": ""},
        {"label": "#1 item (by qty)", "value": f"{top_item_name} ({top_item_qty:,.0f})", "cls": "green"},
    ])

    col1, col2 = st.columns(2)
    with col1:
        top_qty = fdf.groupby("Item name")["Final quantity"].sum().sort_values(ascending=False).head(12).sort_values()
        fig = px.bar(x=top_qty.values, y=top_qty.index, orientation="h",
                     labels={"x": "Units sold", "y": ""}, title="Most-ordered items (overall, selected branches)")
        fig.update_traces(marker_color=THEMES[mode]["gold"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)
    with col2:
        top_rev = fdf.groupby("Item name")["Revenue"].sum().sort_values(ascending=False).head(12).sort_values()
        fig = px.bar(x=top_rev.values, y=top_rev.index, orientation="h",
                     labels={"x": "Revenue ($)", "y": ""}, title="Top items by revenue (overall, selected branches)")
        fig.update_traces(marker_color=THEMES[mode]["green"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    st.divider()
    st.markdown("##### 🏪 Best-selling item per branch")
    st.caption("Answers \"what's the #1 item at each location\" directly — useful for prep planning and location-specific promos.")
    rows = []
    for rest, g in fdf.groupby("Restaurant"):
        by_item = g.groupby("Item name")["Final quantity"].sum()
        top_name = by_item.idxmax()
        rows.append({
            "Branch": branch_label(rest), "Top item": top_name, "Units sold": by_item.max(),
            "Revenue from top item": g[g["Item name"] == top_name]["Revenue"].sum(),
            "Distinct items sold": g["Item name"].nunique(),
            "Total branch item revenue": g["Revenue"].sum(),
        })
    branch_top = pd.DataFrame(rows).sort_values("Total branch item revenue", ascending=False).reset_index(drop=True)
    st.dataframe(
        branch_top.style.format({"Units sold": "{:,.0f}", "Revenue from top item": "${:,.0f}",
                                  "Total branch item revenue": "${:,.0f}"})
        .background_gradient(subset=["Total branch item revenue"], cmap="YlGn"),
        use_container_width=True, hide_index=True,
    )

    st.markdown("##### 🔍 Explore items for a specific branch")
    branch_pick = st.selectbox("Branch", [branch_label(r) for r in fdf["Restaurant"].unique()], key="menu_branch_pick")
    branch_full = [r for r in fdf["Restaurant"].unique() if branch_label(r) == branch_pick][0]
    bdf = fdf[fdf["Restaurant"] == branch_full]
    top_b = bdf.groupby("Item name").agg(Units=("Final quantity", "sum"), Revenue=("Revenue", "sum")).sort_values("Units", ascending=False).head(10)
    fig = px.bar(top_b.reset_index(), x="Units", y="Item name", orientation="h",
                 title=f"Top 10 items at {branch_pick}", labels={"Item name": ""})
    fig.update_traces(marker_color=THEMES[mode]["gold"])
    fig.update_yaxes(categoryorder="total ascending")
    st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    # --- Customer ratings overlay (sparse, shown honestly as a smaller add-on) ---
    st.divider()
    st.markdown("##### ⭐ Customer ratings by item (where reviewed)")
    if reviews_df.empty:
        st.info("No item-level review data found. Drop a `menu_item_reviews*.csv` file into `data/` to enable this section.")
    else:
        rmask = reviews_df["Restaurant"].isin(sel_restaurants) & reviews_df["Date ordered"].between(start, end)
        rdf = reviews_df[rmask]
        if rdf.empty:
            st.caption("No item reviews in the current filter selection.")
        else:
            st.caption(f"Based on {len(rdf):,} item review(s) — a much smaller sample than total orders, so treat as directional, not definitive.")
            by_item_rating = rdf.groupby("Item name")["Rating value"].agg(["mean", "count"]).sort_values("mean")
            fig = px.bar(by_item_rating.reset_index(), x="mean", y="Item name", orientation="h",
                         labels={"mean": "Average rating", "Item name": ""}, title="Average rating by reviewed item",
                         hover_data={"count": True})
            fig.update_traces(marker_color=THEMES[mode]["red"])
            st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    with st.expander("📄 View / download filtered item-sales data"):
        st.dataframe(fdf, use_container_width=True)
        st.download_button("Download CSV", fdf.to_csv(index=False), "filtered_item_catalog.csv")


# ---------------------------------------------------------------------------
# Delivery ops
# ---------------------------------------------------------------------------
def delivery_ops_tab(df, sel_restaurants, start, end, mode):
    if df.empty:
        st.info("No order-history data found. Drop an `order_history*.csv` file into `data/` to enable this tab.")
        return

    mask = df["Restaurant"].isin(sel_restaurants) & df["Date ordered"].between(start, end)
    fdf = df[mask]
    if no_data_guard(fdf):
        return

    section_tag("Delivery & operations")
    st.caption("Prep time, courier waits, and total delivery time — from Uber Eats order-history exports.")

    cancel_rate = (fdf["Order status"].astype(str).str.lower() == "cancelled").mean() * 100 if len(fdf) else 0
    kpi_row([
        {"label": "Orders", "value": f"{len(fdf):,}", "cls": ""},
        {"label": "Avg prep time", "value": f"{fdf['Original prep time'].mean():.1f} min" if len(fdf) else "–", "cls": ""},
        {"label": "Avg total delivery time", "value": f"{fdf['Total delivery time'].mean():.1f} min" if len(fdf) else "–", "cls": "green"},
        {"label": "Cancellation rate", "value": f"{cancel_rate:.1f}%", "cls": "red"},
    ])

    col1, col2 = st.columns(2)
    with col1:
        by_rest = fdf.groupby("Restaurant")["Total delivery time"].mean().sort_values()
        fig = px.bar(x=by_rest.values, y=[branch_label(r) for r in by_rest.index], orientation="h",
                     labels={"x": "Avg total delivery time (min)", "y": ""}, title="Delivery speed by restaurant")
        fig.update_traces(marker_color=THEMES[mode]["green"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)
    with col2:
        by_rest_wait = fdf.groupby("Restaurant")["Courier waiting time (restaurant)"].mean().sort_values(ascending=False)
        fig = px.bar(x=by_rest_wait.values, y=[branch_label(r) for r in by_rest_wait.index], orientation="h",
                     labels={"x": "Avg courier wait at restaurant (min)", "y": ""}, title="Courier wait time by restaurant")
        fig.update_traces(marker_color=THEMES[mode]["red"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    trend = fdf.groupby(fdf["Date ordered"].dt.floor("D"))["Total delivery time"].mean().reset_index()
    trend = reindex_daily_gaps(trend, "Date ordered", "Total delivery time")
    fig = px.area(trend, x="Date ordered", y="Total delivery time", markers=True, title="Average delivery time over time")
    fig.update_traces(line_color=THEMES[mode]["gold"], fillcolor=THEMES[mode]["gold"], opacity=0.8, connectgaps=False)
    if trend["Total delivery time"].isna().any():
        fig.add_annotation(text="Gaps = no delivery data for that stretch", showarrow=False,
                            xref="paper", yref="paper", x=0.5, y=-0.18, font=dict(size=11, color=THEMES[mode]["text_dim"]))
    st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    with st.expander("📄 View / download filtered delivery-ops data"):
        st.dataframe(fdf, use_container_width=True)
        st.download_button("Download CSV", fdf.to_csv(index=False), "filtered_delivery_ops.csv")


# ---------------------------------------------------------------------------
# Payout history
# ---------------------------------------------------------------------------
def payout_summary_tab(df, sel_restaurants, mode):
    if df.empty:
        st.info("No payout-summary data found. Drop a `payout_summary_*.csv` file into `data/` to enable this tab.")
        return

    fdf = df[df["Restaurant"].isin(sel_restaurants)]
    if no_data_guard(fdf):
        return

    section_tag("Payout history")
    st.caption("Payout batches per branch, straight from Uber Eats Payout Summary exports (not affected by the date filter above — this tab shows your full available payout history).")

    kpi_row([
        {"label": "Payout records", "value": f"{len(fdf):,}", "cls": ""},
        {"label": "Total orders", "value": f"{int(fdf['Order Count'].sum()):,}" if "Order Count" in fdf.columns else "–", "cls": ""},
        {"label": "Total payout", "value": f"${fdf['Total payout'].sum():,.0f}", "cls": "green"},
        {"label": "Avg payout / month", "value": f"${fdf.groupby('Period')['Total payout'].sum().mean():,.0f}" if len(fdf) else "–", "cls": ""},
    ])

    col1, col2 = st.columns(2)
    with col1:
        by_rest = fdf.groupby("Restaurant")["Total payout"].sum().sort_values()
        fig = px.bar(x=by_rest.values, y=[branch_label(r) for r in by_rest.index], orientation="h",
                     labels={"x": "Total payout ($)", "y": ""}, title="Total payout by restaurant")
        fig.update_traces(marker_color=THEMES[mode]["green"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)
    with col2:
        monthly = fdf.groupby("Period")["Total payout"].sum().reset_index().sort_values("Period")
        monthly["Month"] = monthly["Period"].map(month_label)
        fig = px.line(monthly, x="Month", y="Total payout", markers=True, title="Payout by month (all selected branches)")
        fig.update_traces(line_color=THEMES[mode]["gold"])
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)

    st.markdown("###### Payout by branch, by month")
    branch_month = fdf.pivot_table(index="Restaurant", columns="Period", values="Total payout", aggfunc="sum", fill_value=0)
    branch_month.index = [branch_label(r) for r in branch_month.index]
    branch_month.columns = [month_label(c) for c in branch_month.columns]
    st.dataframe(branch_month.style.format("${:,.0f}").background_gradient(cmap="YlOrBr" if mode == "light" else "YlOrBr_r", axis=1),
                 use_container_width=True)

    with st.expander("📄 View / download filtered payout data"):
        st.dataframe(fdf, use_container_width=True)
        st.download_button("Download CSV", fdf.to_csv(index=False), "filtered_payout_summary.csv")


# ---------------------------------------------------------------------------
# Trends & Comparison — new, more interactive cross-period / cross-branch view
# ---------------------------------------------------------------------------
def trends_tab(ratings_df, sales_df, payout_df, ops_df, sel_restaurants, sel_labels, mode):
    section_tag("Trends & branch comparison")
    st.caption("Month-over-month performance and side-by-side branch comparison, independent of the date-range filter above (uses your full available history).")

    metric_options = {
        "Total sales ($)": ("sales", "Total order (incl. tax)", "sum"),
        "Total payout ($)": ("payout", "Total payout", "sum"),
        "Order count": ("sales", "Total order (incl. tax)", "count"),
        "Avg rating (★)": ("ratings", "Rating value", "mean"),
    }
    c1, c2 = st.columns([2, 3])
    with c1:
        metric_name = st.selectbox("Metric", list(metric_options.keys()), key="trend_metric")
    src_key, col, agg = metric_options[metric_name]
    src_df = {"sales": sales_df, "payout": payout_df, "ratings": ratings_df}[src_key]

    if src_df.empty or "Period" not in src_df.columns:
        st.info("Not enough data with a usable date to build a trend for this metric yet.")
        return

    fdf = src_df[src_df["Restaurant"].isin(sel_restaurants)] if "Restaurant" in src_df.columns else src_df
    if fdf.empty:
        st.info("No data for the selected restaurant(s) for this metric.")
        return

    # --- Month-over-month summary (all selected branches combined) ---
    monthly = fdf.groupby("Period")[col].agg(agg).sort_index().reset_index()
    monthly["Month"] = monthly["Period"].map(month_label)
    # Only compute a MoM % when the previous row is the ACTUAL preceding
    # calendar month — otherwise (e.g. Jan then May, with Feb-Apr missing)
    # the raw pct_change would silently compare across a data gap and read
    # as if it were one month's change.
    period_idx = pd.PeriodIndex(monthly["Period"], freq="M")
    is_adjacent = pd.Series([False] + [(period_idx[i] - period_idx[i - 1]).n == 1 for i in range(1, len(period_idx))])
    raw_pct = monthly[col].pct_change() * 100
    monthly["MoM change"] = raw_pct.where(is_adjacent)
    has_gaps = (~is_adjacent[1:]).any() if len(is_adjacent) > 1 else False

    fig = px.bar(monthly, x="Month", y=col, title=f"{metric_name} — month over month (all selected branches)")
    colors = [THEMES[mode]["green"] if v >= 0 or pd.isna(v) else THEMES[mode]["red"] for v in monthly["MoM change"]]
    fig.update_traces(marker_color=colors)
    st.plotly_chart(style_fig(fig, mode), use_container_width=True)
    if has_gaps:
        st.caption("⚠️ Some bars aren't from consecutive calendar months (no export covers the months in between) — MoM % is left blank there rather than comparing across the gap.")

    if len(monthly) >= 2:
        latest, prev = monthly.iloc[-1], monthly.iloc[-2]
        d, pct = period_over_period_delta(latest[col], prev[col])
        gap_note = "" if is_adjacent.iloc[-1] else " (not consecutive months — gap in between)"
        kpi_row([
            {"label": f"{latest['Month']} ({metric_name})", "value": (f"${latest[col]:,.0f}" if "$" in metric_name else f"{latest[col]:,.2f}"), "cls": ""},
            {"label": f"vs {prev['Month']}{gap_note}", "value": pct or "–", "cls": "green" if (d or 0) >= 0 else "red",
             "delta_text": None},
        ])

    st.markdown("###### Monthly detail")
    show = monthly[["Month", col, "MoM change"]].rename(columns={col: metric_name})
    st.dataframe(
        show.style.format({metric_name: "${:,.0f}" if "$" in metric_name else "{:,.2f}", "MoM change": "{:+.1f}%"})
        .background_gradient(subset=["MoM change"], cmap="RdYlGn", vmin=-30, vmax=30),
        use_container_width=True, hide_index=True,
    )

    st.divider()

    # --- Branch comparison ---
    st.markdown("##### 🆚 Compare branches side by side")
    label_to_fulls, full_to_label, all_labels = build_branch_maps(fdf["Restaurant"]) if "Restaurant" in fdf.columns else ({}, {}, [])
    default_compare = sel_labels[:3] if len(sel_labels) >= 3 else sel_labels
    compare_labels = st.multiselect("Branches to compare", sel_labels, default=default_compare, key="compare_branches")

    if compare_labels and "Restaurant" in fdf.columns:
        compare_full = [f for l in compare_labels for f in label_to_fulls.get(l, [])]
        cdf = fdf[fdf["Restaurant"].isin(compare_full)]

        # Build a proper continuous month axis (real dates, not string labels)
        # and reindex EACH branch onto it separately, so: (a) months are
        # always in correct chronological order regardless of which branch's
        # data happened to be read first, and (b) a branch with no data in a
        # given month shows an honest break in its line instead of Plotly
        # silently connecting across a month it has no data for.
        full_periods = pd.period_range(cdf["Period"].min(), cdf["Period"].max(), freq="M") if len(cdf) else []
        rows = []
        for branch_full in compare_full:
            bser = cdf[cdf["Restaurant"] == branch_full].groupby("Period")[col].agg(agg)
            bser = bser.reindex([str(p) for p in full_periods])
            for p, v in zip(full_periods, bser.values):
                rows.append({"Month_dt": p.to_timestamp(), "Branch": branch_label(branch_full), col: v})
        branch_monthly = pd.DataFrame(rows)

        fig = px.line(branch_monthly, x="Month_dt", y=col, color="Branch", markers=True,
                       title=f"{metric_name} by branch, by month", color_discrete_sequence=BRANCH_COLORWAY,
                       labels={"Month_dt": "Month"})
        fig.update_traces(connectgaps=False)
        fig.update_xaxes(tickformat="%b %Y", dtick="M1")
        if branch_monthly[col].isna().any():
            st.caption("Breaks in a line mean that branch has no data for that month — not zero.")
        st.plotly_chart(style_fig(fig, mode), use_container_width=True)

        st.markdown("###### Ranked totals over the selected branches (full history)")
        ranked = cdf.groupby("Restaurant")[col].agg(agg).sort_values(ascending=False).reset_index()
        ranked["Branch"] = ranked["Restaurant"].map(branch_label)
        ranked = ranked[["Branch", col]].rename(columns={col: metric_name})
        st.dataframe(
            ranked.style.format({metric_name: "${:,.0f}" if "$" in metric_name else "{:,.2f}"})
            .bar(subset=[metric_name], color=THEMES[mode]["gold"]),
            use_container_width=True, hide_index=True,
        )
    else:
        st.info("Pick at least one branch above to compare.")

    st.divider()
    branch_scorecard(ratings_df, sales_df, payout_df, ops_df, sel_restaurants, sel_labels, mode)


def branch_scorecard(ratings_df, sales_df, payout_df, ops_df, sel_restaurants, sel_labels, mode):
    st.markdown("##### 🏆 Branch scorecard")
    st.caption("A composite 0-100 score per branch blending sales, ratings, delivery speed, and cancellation rate — each normalized against your other selected branches. Click any column header to sort.")

    all_full = sel_restaurants
    scorecard = pd.DataFrame({"Restaurant": all_full})
    scorecard["Branch"] = scorecard["Restaurant"].map(branch_label)

    if len(sales_df) and "Restaurant" in sales_df.columns:
        s_agg = sales_df[sales_df["Restaurant"].isin(all_full)].groupby("Restaurant")["Total order (incl. tax)"].sum()
        scorecard["Total sales"] = scorecard["Restaurant"].map(s_agg).fillna(0)
    else:
        scorecard["Total sales"] = 0

    if len(ratings_df) and "Restaurant" in ratings_df.columns:
        r_agg = ratings_df[ratings_df["Restaurant"].isin(all_full)].groupby("Restaurant")["Rating value"].mean()
        scorecard["Avg rating"] = scorecard["Restaurant"].map(r_agg)
    else:
        scorecard["Avg rating"] = pd.NA

    if ops_df is not None and len(ops_df) and "Restaurant" in ops_df.columns:
        d_agg = ops_df[ops_df["Restaurant"].isin(all_full)].groupby("Restaurant")["Total delivery time"].mean()
        c_agg = (ops_df[ops_df["Restaurant"].isin(all_full)].assign(is_cancel=lambda d: d["Order status"].astype(str).str.lower() == "cancelled")
                 .groupby("Restaurant")["is_cancel"].mean() * 100)
        scorecard["Avg delivery (min)"] = scorecard["Restaurant"].map(d_agg)
        scorecard["Cancel rate %"] = scorecard["Restaurant"].map(c_agg)
    else:
        scorecard["Avg delivery (min)"] = pd.NA
        scorecard["Cancel rate %"] = pd.NA

    def norm(series, higher_is_better=True):
        s = series.astype(float)
        if s.notna().sum() < 2 or s.max() == s.min():
            return pd.Series(50.0, index=s.index)
        n = (s - s.min()) / (s.max() - s.min()) * 100
        return n if higher_is_better else 100 - n

    parts = []
    weights = []
    if scorecard["Total sales"].notna().any():
        parts.append(norm(scorecard["Total sales"], True)); weights.append(0.35)
    if scorecard["Avg rating"].notna().any():
        parts.append(norm(scorecard["Avg rating"], True)); weights.append(0.35)
    if scorecard["Avg delivery (min)"].notna().any():
        parts.append(norm(scorecard["Avg delivery (min)"], False)); weights.append(0.15)
    if scorecard["Cancel rate %"].notna().any():
        parts.append(norm(scorecard["Cancel rate %"], False)); weights.append(0.15)

    if parts:
        w_sum = sum(weights)
        scorecard["Score"] = sum(p.fillna(50) * (w / w_sum) for p, w in zip(parts, weights))
    else:
        scorecard["Score"] = pd.NA

    display = scorecard.drop(columns=["Restaurant"]).sort_values("Score", ascending=False).reset_index(drop=True)
    display.index = display.index + 1
    st.dataframe(
        display.style.format({
            "Total sales": "${:,.0f}", "Avg rating": "{:.2f}★", "Avg delivery (min)": "{:.1f} min",
            "Cancel rate %": "{:.1f}%", "Score": "{:.0f}/100",
        }, na_rep="–").background_gradient(subset=["Score"], cmap="RdYlGn", vmin=0, vmax=100),
        use_container_width=True,
    )

    # Radar chart for up to 4 branches so the shape comparison stays readable
    radar_candidates = display["Branch"].head(6).tolist()
    radar_pick = st.multiselect("Compare shapes on a radar chart", radar_candidates,
                                 default=radar_candidates[:3], key="scorecard_radar", max_selections=4)
    if radar_pick:
        axes = ["Total sales", "Avg rating", "Avg delivery (min)", "Cancel rate %"]
        avail_axes = [a for a in axes if scorecard[a].notna().any()]
        if len(avail_axes) >= 3:
            fig = go.Figure()
            for branch in radar_pick:
                row = scorecard[scorecard["Branch"] == branch].iloc[0]
                vals = []
                for a in avail_axes:
                    higher_better = a not in ("Avg delivery (min)", "Cancel rate %")
                    n = norm(scorecard[a], higher_better)
                    vals.append(n[scorecard["Branch"] == branch].values[0])
                vals.append(vals[0])
                fig.add_trace(go.Scatterpolar(r=vals, theta=avail_axes + [avail_axes[0]], fill="toself", name=branch))
            fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 100])), showlegend=True,
                               title="Branch shape comparison (normalized 0-100, higher = better on every axis)")
            st.plotly_chart(style_fig(fig, mode), use_container_width=True)
        else:
            st.caption("Not enough distinct metrics available yet to draw a radar chart.")


# ---------------------------------------------------------------------------
# AI Assistant
# ---------------------------------------------------------------------------
def ai_assistant_tab(ratings_df, sales_df, item_catalog_df, ops_df, payout_df, sel_restaurants, sel_labels, start, end, mode):
    section_tag("AI business assistant")
    # Ground the assistant in exactly what's currently selected in the
    # sidebar — not the full dataset — so its answers match what the person
    # is actually looking at. Payout history intentionally ignores the date
    # filter here too, matching the Payout History tab's own behavior.
    r_f = ratings_df[ratings_df["Restaurant"].isin(sel_restaurants) & ratings_df["Date ordered"].between(start, end)] if len(ratings_df) else ratings_df
    s_f = sales_df[sales_df["Restaurant"].isin(sel_restaurants) & sales_df["Order date"].between(start, end)] if len(sales_df) else sales_df
    i_f = item_catalog_df[item_catalog_df["Restaurant"].isin(sel_restaurants) & item_catalog_df["Order date"].between(start, end)] if len(item_catalog_df) else item_catalog_df
    o_f = ops_df[ops_df["Restaurant"].isin(sel_restaurants) & ops_df["Date ordered"].between(start, end)] if len(ops_df) else ops_df
    p_f = payout_df[payout_df["Restaurant"].isin(sel_restaurants)] if len(payout_df) else payout_df

    data_context = build_data_context(r_f, s_f, i_f, o_f, p_f, sel_labels)
    username = st.session_state.get("user", "guest")
    chatbot.render_chat_tab(data_context, THEMES[mode], username)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    if not st.session_state.get("authenticated"):
        login_screen()
        return

    mode = sidebar_header_and_theme()
    inject_css(mode)

    ratings_df = load_ratings()
    sales_df = load_sales()
    menu_df = load_menu_items()
    item_catalog_df = load_item_catalog()
    ops_df = load_order_history()
    payout_df = load_payout_summary()

    st.title("🥙 Ali Baba's Shawarma — Restaurant Performance Dashboard")
    st.caption("Toronto locations · live filters apply across every tab")

    sel_restaurants, sel_labels, start, end = global_filters(ratings_df, sales_df, item_catalog_df, ops_df, payout_df)

    lookup_query = order_lookup_sidebar()
    if lookup_query:
        render_order_lookup(lookup_query, ratings_df, sales_df, ops_df)

    tabs = st.tabs([
        "⭐ Ratings", "💰 Sales / Payout", "🔗 Merged insights", "🕒 Rush hour",
        "🍽️ Menu items", "🚴 Delivery ops", "💵 Payout history", "📈 Trends & compare", "🤖 AI assistant",
    ])
    with tabs[0]:
        ratings_tab(ratings_df, sel_restaurants, start, end, mode)
    with tabs[1]:
        sales_tab(sales_df, sel_restaurants, start, end, mode)
    with tabs[2]:
        merged_tab(sel_restaurants, start, end, mode)
    with tabs[3]:
        rush_tab(sales_df, sel_restaurants, start, end, mode)
    with tabs[4]:
        menu_items_tab(item_catalog_df, menu_df, sel_restaurants, start, end, mode)
    with tabs[5]:
        delivery_ops_tab(ops_df, sel_restaurants, start, end, mode)
    with tabs[6]:
        payout_summary_tab(payout_df, sel_restaurants, mode)
    with tabs[7]:
        trends_tab(ratings_df, sales_df, payout_df, ops_df, sel_restaurants, sel_labels, mode)
    with tabs[8]:
        ai_assistant_tab(ratings_df, sales_df, item_catalog_df, ops_df, payout_df, sel_restaurants, sel_labels, start, end, mode)


if __name__ == "__main__":
    main()
