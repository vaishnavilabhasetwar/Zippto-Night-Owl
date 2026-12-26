
from pathlib import Path
import re

import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Zippto | Night Owl Analytics",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = (
    BASE_DIR
    / "data"
    / "cleaned"
    / "orders_since_launch_dashboard.csv"
)


# =========================================================
# 2. SESSION STATE
# =========================================================

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = True

if "ai_mode" not in st.session_state:
    st.session_state.ai_mode = True

if "page" not in st.session_state:
    st.session_state.page = "Overview"

if "chart_detail" not in st.session_state:
    st.session_state.chart_detail = None


# =========================================================
# 3. SIDEBAR THEME CONTROLS
# =========================================================

st.sidebar.markdown("## 🌙 ZIPPTO ANALYTICS")
st.sidebar.caption("Night Owl | Business Intelligence")

st.session_state.dark_mode = st.sidebar.toggle(
    "🌙 Dark Mode",
    value=st.session_state.dark_mode
)

st.session_state.ai_mode = st.sidebar.toggle(
    "🤖 AI Insights Mode",
    value=st.session_state.ai_mode
)

dark = st.session_state.dark_mode
ai_mode = st.session_state.ai_mode


# =========================================================
# 4. THEME COLORS
# =========================================================

if dark:
    BG = "#0B1020"
    PANEL = "#151D32"
    TEXT = "#F1F5F9"
    MUTED = "#A7B4CC"
    BORDER = "#33415C"
    TAG_BG = "#49317D"
    PLOT_TEMPLATE = "plotly_dark"
else:
    BG = "#F3F6FC"
    PANEL = "#FFFFFF"
    TEXT = "#172033"
    MUTED = "#526078"
    BORDER = "#D5DFEC"
    TAG_BG = "#344B75"
    PLOT_TEMPLATE = "plotly_white"


# =========================================================
# 5. PROFESSIONAL CSS
# =========================================================

st.markdown(f"""
<style>

.stApp {{
    background-color: {BG};
    color: {TEXT};
}}

[data-testid="stSidebar"] {{
    background-color: {PANEL};
}}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {{
    color: {TEXT} !important;
}}

.stApp h1,
.stApp h2,
.stApp h3,
.stApp p,
.stApp label {{
    color: {TEXT};
}}

[data-testid="stWidgetLabel"] * {{
    color: {TEXT} !important;
}}

[data-testid="stCaptionContainer"] * {{
    color: {MUTED} !important;
}}

[data-testid="stMetric"] {{
    background-color: {PANEL};
    padding: 18px;
    border-radius: 15px;
    border: 1px solid {BORDER};
    animation: appear 0.7s ease;
}}

[data-testid="stMetricLabel"] {{
    color: {MUTED} !important;
}}

[data-testid="stMetricValue"] {{
    color: {TEXT} !important;
}}

[data-baseweb="tag"] {{
    background-color: {TAG_BG} !important;
}}

[data-baseweb="tag"] span {{
    color: #FFFFFF !important;
}}

div.stButton > button {{
    border-radius: 10px;
    border: 1px solid #6477FF;
    padding: 8px 16px;
    transition: 0.25s;
}}

div.stButton > button:hover {{
    border-color: #22D3EE;
    transform: translateY(-2px);
}}

.hero {{
    padding: 30px;
    border-radius: 20px;
    background: linear-gradient(
        120deg,
        #18264A,
        #49317D,
        #116477
    );
    color: white;
    margin-bottom: 25px;
    animation: appear 0.8s ease;
}}

.hero h1 {{
    color: white !important;
    font-size: 38px;
}}

.hero p {{
    color: #E0EAFF !important;
    font-size: 17px;
}}

.insight {{
    padding: 18px;
    border-radius: 13px;
    background-color: {PANEL};
    border: 1px solid {BORDER};
    border-left: 5px solid #22D3EE;
    margin: 12px 0;
}}

.section-heading {{
    padding: 10px 0;
    border-bottom: 1px solid {BORDER};
    margin-bottom: 15px;
}}

@keyframes appear {{
    from {{
        opacity: 0;
        transform: translateY(12px);
    }}
    to {{
        opacity: 1;
        transform: translateY(0);
    }}
}}

</style>
""", unsafe_allow_html=True)


# =========================================================
# 6. LOAD DATA
# =========================================================

@st.cache_data
def load_data():

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"File not found: {DATA_FILE}"
        )

    data = pd.read_csv(DATA_FILE)

    data.columns = data.columns.str.strip()

    if "created_at_ist" not in data.columns:
        raise ValueError(
            "created_at_ist column is missing."
        )

    data["created_at_ist"] = pd.to_datetime(
        data["created_at_ist"],
        errors="coerce"
    )

    data["gmv"] = pd.to_numeric(
        data["gmv"],
        errors="coerce"
    )

    if "contribution_margin" in data.columns:
        data["contribution_margin"] = pd.to_numeric(
            data["contribution_margin"],
            errors="coerce"
        )
    else:
        data["contribution_margin"] = np.nan

    if "period" not in data.columns:
        hours = data["created_at_ist"].dt.hour

        data["period"] = np.where(
            hours.between(0, 3),
            "Night",
            "Day"
        )

    if "week" not in data.columns:
        data["week"] = (
            data["created_at_ist"]
            .dt.to_period("W")
            .astype(str)
        )

    if "hour" not in data.columns:
        data["hour"] = data["created_at_ist"].dt.hour

    if "experiment_group" not in data.columns:
        data["experiment_group"] = "Not available"

    if "customer_id" not in data.columns:
        data["customer_id"] = "Unknown"

    for col in [
        "delivered_minutes",
        "promised_minutes",
        "refunded_gmv"
    ]:
        if col in data.columns:
            data[col] = pd.to_numeric(
                data[col],
                errors="coerce"
            )

    return data


try:
    df = load_data()

except Exception as error:
    st.error("Unable to load the dashboard data.")
    st.exception(error)
    st.stop()


# =========================================================
# 7. CHECK REQUIRED COLUMNS
# =========================================================

required_columns = [
    "order_id",
    "city",
    "gmv",
    "period",
    "created_at_ist"
]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    st.error(
        f"Missing required columns: {missing_columns}"
    )
    st.stop()

if df["contribution_margin"].isna().all():
    st.warning(
        "Contribution margin is not available in this CSV. "
        "Profit charts will show N/A until the analysis "
        "script exports this column."
    )


# =========================================================
# 8. SIDEBAR FILTERS
# =========================================================

st.sidebar.divider()
st.sidebar.subheader("🎛️ Dashboard Filters")

city_options = sorted(
    df["city"].dropna().unique().tolist()
)

period_options = ["Day", "Night"]

week_options = sorted(
    df["week"].dropna().unique().tolist()
)

group_options = sorted(
    df["experiment_group"].dropna().unique().tolist()
)

selected_cities = st.sidebar.multiselect(
    "Select Cities",
    city_options,
    default=city_options
)

selected_periods = st.sidebar.multiselect(
    "Select Period",
    period_options,
    default=period_options
)

selected_weeks = st.sidebar.multiselect(
    "Select Weeks",
    week_options,
    default=week_options
)

selected_groups = st.sidebar.multiselect(
    "Experiment Group",
    group_options,
    default=group_options
)


# =========================================================
# 9. FILTER DATA
# =========================================================

filtered = df[
    df["city"].isin(selected_cities)
    & df["period"].isin(selected_periods)
    & df["week"].isin(selected_weeks)
    & df["experiment_group"].isin(selected_groups)
].copy()

if filtered.empty:
    st.warning(
        "No data available for the selected filters."
    )
    st.stop()


# =========================================================
# 10. NAVIGATION
# =========================================================

pages = [
    "Overview",
    "Profit Analysis",
    "City Analysis",
    "Time Analysis",
    "AI Forecast",
    "Business Insights",
    "Chart Details"
]

if st.session_state.page not in pages:
    st.session_state.page = "Overview"

selected_page = st.sidebar.radio(
    "📍 Navigation",
    pages,
    index=pages.index(st.session_state.page)
)

st.session_state.page = selected_page


# =========================================================
# 11. HEADER
# =========================================================

st.markdown("""
<div class="hero">
    <h1>🌙 ZIPPT0 NIGHT OWL</h1>
    <p>Are late-night orders making or losing money?</p>
    <p>Interactive Business Intelligence Dashboard</p>
</div>
""", unsafe_allow_html=True)


# =========================================================
# 12. COMMON CALCULATIONS
# =========================================================

orders = len(filtered)

total_gmv = filtered["gmv"].sum()

aov = filtered["gmv"].mean()

margin_available = (
    filtered["contribution_margin"].notna().any()
)

margin = (
    filtered["contribution_margin"].mean()
    if margin_available
    else np.nan
)

night = filtered[
    filtered["period"] == "Night"
]

day = filtered[
    filtered["period"] == "Day"
]

night_margin = (
    night["contribution_margin"].mean()
    if not night.empty and margin_available
    else np.nan
)

day_margin = (
    day["contribution_margin"].mean()
    if not day.empty and margin_available
    else np.nan
)

if {
    "delivered_minutes",
    "promised_minutes"
}.issubset(filtered.columns):

    valid_delivery = filtered.dropna(
        subset=[
            "delivered_minutes",
            "promised_minutes"
        ]
    )

    on_time = (
        (
            valid_delivery["delivered_minutes"]
            <= valid_delivery["promised_minutes"]
        ).mean() * 100
        if not valid_delivery.empty
        else np.nan
    )

else:
    on_time = np.nan


# =========================================================
# 13. CHART STYLE FUNCTION
# =========================================================

def style_chart(fig, height=400):

    fig.update_layout(
        template=PLOT_TEMPLATE,
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT),
        margin=dict(
            l=20,
            r=20,
            t=65,
            b=30
        ),
        legend_title_text=""
    )

    return fig


# =========================================================
# 14. CHART EXPLANATION FUNCTION
# =========================================================

def chart_explorer(
    chart_name,
    explanation,
    finding,
    key
):

    if st.button(
        f"🔍 Explore {chart_name}",
        key=key
    ):

        st.session_state.chart_detail = {
            "name": chart_name,
            "explanation": explanation,
            "finding": finding
        }

        st.session_state.page = "Chart Details"

        st.rerun()


# =========================================================
# 15. CHART DETAILS PAGE
# =========================================================

if selected_page == "Chart Details":

    st.title("📊 Chart Explanation")

    detail = st.session_state.chart_detail

    if detail is None:

        st.info(
            "Please select Explore on a chart first."
        )

    else:

        st.subheader(detail["name"])

        st.markdown(
            f"""
            <div class="insight">
                <h3>What does this graph show?</h3>
                <p>{detail["explanation"]}</p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.subheader("🧠 Business Interpretation")

        st.write(detail["finding"])

        st.divider()

        if st.button("← Back to Overview"):

            st.session_state.page = "Overview"
            st.rerun()


# =========================================================
# 16. OVERVIEW PAGE
# =========================================================

elif selected_page == "Overview":

    st.title("📌 Business Overview")

    # KPI cards
    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Delivered Orders",
        f"{orders:,}"
    )

    c2.metric(
        "Total GMV",
        f"₹{total_gmv:,.0f}"
    )

    c3.metric(
        "Average Order Value",
        f"₹{aov:,.2f}"
    )

    c4.metric(
        "Margin / Order",
        f"₹{margin:,.2f}"
        if pd.notna(margin)
        else "N/A"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Night Orders",
        f"{len(night):,}"
    )

    c2.metric(
        "Day Orders",
        f"{len(day):,}"
    )

    c3.metric(
        "On-time Delivery",
        f"{on_time:.1f}%"
        if pd.notna(on_time)
        else "N/A"
    )

    st.divider()

    # AI INSIGHTS
    if ai_mode:

        st.subheader("🤖 AI Business Insights")

        city_margin = (
            filtered.groupby("city")[
                "contribution_margin"
            ].mean().dropna()
        )

        if not city_margin.empty:

            best_city = city_margin.idxmax()
            worst_city = city_margin.idxmin()

            col1, col2 = st.columns(2)

            col1.success(
                f"🏆 Highest average margin: {best_city} "
                f"(₹{city_margin.max():.2f}/order)"
            )

            col2.warning(
                f"⚠️ Lowest average margin: {worst_city} "
                f"(₹{city_margin.min():.2f}/order)"
            )

        if pd.notna(night_margin) and pd.notna(day_margin):

            if night_margin < day_margin:

                st.warning(
                    "Night orders have a lower average "
                    "contribution margin than day orders."
                )

            else:

                st.success(
                    "Night orders have a higher average "
                    "contribution margin than day orders."
                )

        st.caption(
            "Automated data-driven insights, not a generative "
            "AI model or causal business recommendation."
        )

    st.divider()

    # DAY VS NIGHT
    st.subheader("📈 Day vs Night Performance")

    comparison = (
        filtered.groupby("period")
        .agg(
            Orders=("order_id", "count"),
            GMV=("gmv", "sum"),
            AOV=("gmv", "mean"),
            Margin=("contribution_margin", "mean")
        )
        .reset_index()
    )

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            comparison,
            x="period",
            y="Orders",
            color="period",
            title="Orders: Day vs Night",
            text_auto=True,
            color_discrete_map={
                "Day": "#22D3EE",
                "Night": "#8B5CF6"
            }
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        chart_explorer(
            "Day vs Night Orders",
            "Compares delivered daytime orders with "
            "delivered nighttime orders.",
            f"Day orders: {len(day):,}. "
            f"Night orders: {len(night):,}.",
            "explore_day_night"
        )

    with col2:

        if margin_available:

            fig = px.bar(
                comparison,
                x="period",
                y="Margin",
                color="period",
                title="Contribution Margin per Order",
                text_auto=".2f",
                color_discrete_map={
                    "Day": "#22D3EE",
                    "Night": "#8B5CF6"
                }
            )

            fig.add_hline(
                y=0,
                line_dash="dash"
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

            chart_explorer(
                "Contribution Margin",
                "Shows the average contribution margin "
                "for daytime and nighttime orders.",
                f"Day: ₹{day_margin:.2f}. "
                f"Night: ₹{night_margin:.2f}.",
                "explore_margin"
            )

        else:
            st.info(
                "Contribution margin data is not available."
            )

    st.divider()

    # CITY PERFORMANCE
    st.subheader("🏙️ City Performance")

    city_data = (
        filtered.groupby("city")
        .agg(
            Orders=("order_id", "count"),
            GMV=("gmv", "sum"),
            Margin=("contribution_margin", "mean")
        )
        .reset_index()
    )

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            city_data.sort_values(
                "GMV",
                ascending=False
            ),
            x="city",
            y="GMV",
            color="GMV",
            title="GMV by City",
            color_continuous_scale="Tealgrn"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        chart_explorer(
            "City GMV",
            "Compares total gross merchandise value "
            "across cities.",
            "The tallest bar indicates the city "
            "with the highest GMV.",
            "explore_city_gmv"
        )

    with col2:

        if margin_available:

            fig = px.bar(
                city_data.sort_values("Margin"),
                x="city",
                y="Margin",
                color="Margin",
                title="Average Contribution Margin by City",
                color_continuous_scale="RdYlGn",
                color_continuous_midpoint=0
            )

            fig.add_hline(
                y=0,
                line_dash="dash"
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

            chart_explorer(
                "City Profitability",
                "Compares average contribution margin "
                "per order across cities.",
                "Negative margin means an average loss "
                "per order under the costs included.",
                "explore_city_margin"
            )

    st.divider()

    # WEEKLY TREND
    st.subheader("📅 Weekly Order Trend")

    weekly = (
        filtered.groupby(["week", "period"])
        .size()
        .reset_index(name="orders")
    )

    fig = px.line(
        weekly,
        x="week",
        y="orders",
        color="period",
        markers=True,
        title="Weekly Day and Night Orders",
        color_discrete_map={
            "Day": "#22D3EE",
            "Night": "#A78BFA"
        }
    )

    st.plotly_chart(
        style_chart(fig, 430),
        use_container_width=True
    )

    chart_explorer(
        "Weekly Order Trend",
        "Shows how the number of delivered orders "
        "changes from week to week.",
        "Use this graph to identify increasing or "
        "decreasing order trends and compare Day vs Night.",
        "explore_weekly"
    )

    st.divider()

    # ORDER DISTRIBUTION
    st.subheader("🍩 Order Distribution")

    period_counts = (
        filtered.groupby("period")
        .size()
        .reset_index(name="Orders")
    )

    fig = px.pie(
        period_counts,
        names="period",
        values="Orders",
        hole=0.55,
        title="Day and Night Order Share",
        color="period",
        color_discrete_map={
            "Day": "#22D3EE",
            "Night": "#8B5CF6"
        }
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )

    chart_explorer(
        "Order Distribution",
        "Shows what percentage of delivered orders "
        "occur during Day and Night.",
        f"Night orders: {len(night):,}; "
        f"Day orders: {len(day):,}.",
        "explore_distribution"
    )


# =========================================================
# 17. PROFIT ANALYSIS
# =========================================================

elif selected_page == "Profit Analysis":

    st.title("💰 Profit & Loss Analysis")

    if not margin_available:

        st.warning(
            "Contribution margin is missing. "
            "Check the cleaned dashboard CSV."
        )

    else:

        city_profit = (
            filtered.groupby("city")
            .agg(
                Average_Margin=(
                    "contribution_margin",
                    "mean"
                ),
                Total_Margin=(
                    "contribution_margin",
                    "sum"
                ),
                Orders=("order_id", "count")
            )
            .reset_index()
        )

        if not city_profit.empty:

            best = city_profit.loc[
                city_profit["Average_Margin"].idxmax()
            ]

            worst = city_profit.loc[
                city_profit["Average_Margin"].idxmin()
            ]

            c1, c2 = st.columns(2)

            c1.metric(
                "Highest Average Margin City",
                best["city"],
                f"₹{best['Average_Margin']:.2f}/order"
            )

            c2.metric(
                "Lowest Average Margin City",
                worst["city"],
                f"₹{worst['Average_Margin']:.2f}/order"
            )

        st.subheader("City Profitability Ranking")

        fig = px.bar(
            city_profit.sort_values(
                "Average_Margin"
            ),
            x="city",
            y="Average_Margin",
            color="Average_Margin",
            color_continuous_scale="RdYlGn",
            color_continuous_midpoint=0,
            title="Average Margin per Order by City"
        )

        fig.add_hline(
            y=0,
            line_dash="dash"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        st.subheader("Day vs Night Margin")

        margin_data = (
            filtered.groupby("period")[
                "contribution_margin"
            ].mean().reset_index()
        )

        fig = px.bar(
            margin_data,
            x="period",
            y="contribution_margin",
            color="period",
            title="Average Contribution Margin",
            color_discrete_map={
                "Day": "#22D3EE",
                "Night": "#8B5CF6"
            }
        )

        fig.add_hline(
            y=0,
            line_dash="dash"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        st.subheader("Profitability Details")

        st.dataframe(
            city_profit.sort_values(
                "Average_Margin",
                ascending=False
            ),
            use_container_width=True
        )


# =========================================================
# 18. CITY ANALYSIS
# =========================================================

elif selected_page == "City Analysis":

    st.title("🏙️ City Intelligence")

    city_data = (
        filtered.groupby(["city", "period"])
        .agg(
            Orders=("order_id", "count"),
            GMV=("gmv", "sum"),
            Margin=("contribution_margin", "mean")
        )
        .reset_index()
    )

    fig = px.bar(
        city_data,
        x="city",
        y="Orders",
        color="period",
        barmode="group",
        title="Day and Night Orders by City",
        color_discrete_map={
            "Day": "#22D3EE",
            "Night": "#8B5CF6"
        }
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )

    if margin_available:

        fig = px.bar(
            city_data,
            x="city",
            y="Margin",
            color="period",
            barmode="group",
            title="City-wise Day vs Night Margin",
            color_discrete_map={
                "Day": "#22D3EE",
                "Night": "#8B5CF6"
            }
        )

        fig.add_hline(
            y=0,
            line_dash="dash"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    fig = px.bar(
        city_data,
        x="city",
        y="GMV",
        color="period",
        barmode="group",
        title="City-wise GMV Comparison"
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )

    st.subheader("City Data Table")

    st.dataframe(
        city_data,
        use_container_width=True
    )


# =========================================================
# 19. TIME ANALYSIS
# =========================================================

elif selected_page == "Time Analysis":

    st.title("⏰ Hourly & Delivery Analysis")

    hourly = (
        filtered.groupby("hour")
        .agg(
            Orders=("order_id", "count"),
            Margin=("contribution_margin", "mean")
        )
        .reset_index()
        .sort_values("hour")
    )

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            hourly,
            x="hour",
            y="Orders",
            color="Orders",
            title="Orders by Hour",
            color_continuous_scale="Blues"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with col2:

        if margin_available:

            fig = px.line(
                hourly,
                x="hour",
                y="Margin",
                markers=True,
                title="Average Margin by Hour"
            )

            fig.add_hline(
                y=0,
                line_dash="dash"
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

    if {
        "delivered_minutes",
        "promised_minutes"
    }.issubset(filtered.columns):

        delivery = filtered.dropna(
            subset=[
                "delivered_minutes",
                "promised_minutes"
            ]
        ).copy()

        delivery["Delivery_Status"] = np.where(
            delivery["delivered_minutes"]
            <= delivery["promised_minutes"],
            "On Time",
            "Late"
        )

        delivery_data = (
            delivery.groupby(
                ["period", "Delivery_Status"]
            )
            .size()
            .reset_index(name="Orders")
        )

        fig = px.bar(
            delivery_data,
            x="period",
            y="Orders",
            color="Delivery_Status",
            barmode="stack",
            title="On-time vs Late Deliveries",
            color_discrete_map={
                "On Time": "#10B981",
                "Late": "#F97316"
            }
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    else:

        st.info(
            "Delivery time columns are not available."
        )

    st.subheader("Hourly Order Table")

    st.dataframe(
        hourly,
        use_container_width=True
    )


# =========================================================
# 20. AI FORECAST
# =========================================================

elif selected_page == "AI Forecast":

    st.title("🤖 AI Forecast & Trend Estimation")

    st.info(
        "Experimental forecast using historical weekly "
        "order counts. This is a simple linear trend estimate, "
        "not a trained AI model or guaranteed prediction."
    )

    forecast_period = st.selectbox(
        "Forecast orders for",
        ["All Orders", "Day", "Night"]
    )

    forecast_data = filtered.copy()

    if forecast_period != "All Orders":

        forecast_data = forecast_data[
            forecast_data["period"] == forecast_period
        ]

    weekly = (
        forecast_data.groupby("week")
        .size()
        .reset_index(name="orders")
    )

    weekly = weekly.sort_values(
        "week"
    ).reset_index(drop=True)

    if len(weekly) < 3:

        st.warning(
            "At least 3 weeks of data are needed "
            "to estimate a trend."
        )

    else:

        x = np.arange(len(weekly))

        y = weekly["orders"].values

        slope, intercept = np.polyfit(
            x,
            y,
            1
        )

        future_x = np.arange(
            len(weekly),
            len(weekly) + 4
        )

        predictions = (
            slope * future_x + intercept
        )

        predictions = np.maximum(
            predictions,
            0
        )

        future = pd.DataFrame({
            "Week": [
                "Forecast 1",
                "Forecast 2",
                "Forecast 3",
                "Forecast 4"
            ],
            "Orders": np.round(
                predictions
            ).astype(int),
            "Type": "Estimated"
        })

        history = pd.DataFrame({
            "Week": weekly["week"].astype(str),
            "Orders": weekly["orders"],
            "Type": "Historical"
        })

        combined = pd.concat(
            [history, future],
            ignore_index=True
        )

        fig = px.line(
            combined,
            x="Week",
            y="Orders",
            color="Type",
            markers=True,
            title="Historical Orders and 4-Week Estimate",
            color_discrete_map={
                "Historical": "#22D3EE",
                "Estimated": "#F59E0B"
            }
        )

        st.plotly_chart(
            style_chart(fig, 450),
            use_container_width=True
        )

        st.subheader("Estimated Next Four Weeks")

        st.dataframe(
            future,
            use_container_width=True
        )

        st.caption(
            "This model does not account for seasonality, "
            "holidays, promotions or operational changes. "
            "Use it as an exploratory baseline only."
        )


# =========================================================
# 21. BUSINESS INSIGHTS
# =========================================================

elif selected_page == "Business Insights":

    st.title("🧠 Business Insights")

    st.subheader("🏙️ City Performance")

    if margin_available:

        city_data = (
            filtered.groupby("city")[
                "contribution_margin"
            ]
            .mean()
            .dropna()
            .sort_values(ascending=False)
        )

        if not city_data.empty:

            st.success(
                f"🏆 Highest average margin: "
                f"{city_data.index[0]} "
                f"(₹{city_data.iloc[0]:.2f}/order)"
            )

            st.warning(
                f"⚠️ Lowest average margin: "
                f"{city_data.index[-1]} "
                f"(₹{city_data.iloc[-1]:.2f}/order)"
            )

    else:

        st.info(
            "Margin data is required for city profitability insights."
        )

    st.divider()

    st.subheader("🌙 Night vs Day")

    if night.empty or day.empty:

        st.info(
            "Select both Day and Night in the filters to compare."
        )

    elif margin_available:

        if night_margin < day_margin:

            st.warning(
                "Night orders have lower average contribution "
                "margin than Day orders."
            )

        else:

            st.success(
                "Night orders have higher average contribution "
                "margin than Day orders."
            )

        c1, c2 = st.columns(2)

        c1.metric(
            "Night Margin / Order",
            f"₹{night_margin:.2f}"
        )

        c2.metric(
            "Day Margin / Order",
            f"₹{day_margin:.2f}"
        )

    st.divider()

    st.subheader("📦 Refund Analysis")

    if "refunded_gmv" in filtered.columns:

        refund_data = (
            filtered.groupby("period")
            .agg(
                GMV=("gmv", "sum"),
                Refunds=("refunded_gmv", "sum")
            )
            .reset_index()
        )

        refund_data["Refund_Rate"] = np.where(
            refund_data["GMV"] != 0,
            refund_data["Refunds"]
            / refund_data["GMV"] * 100,
            0
        )

        fig = px.bar(
            refund_data,
            x="period",
            y="Refund_Rate",
            color="period",
            title="Refunded GMV as Percentage of GMV",
            color_discrete_map={
                "Day": "#22D3EE",
                "Night": "#8B5CF6"
            }
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        st.dataframe(
            refund_data,
            use_container_width=True
        )

    else:

        st.info(
            "Refunded GMV data is not available in this CSV."
        )

    st.divider()

    st.subheader("🧪 Experiment Group Summary")

    if "experiment_group" in filtered.columns:

        experiment_data = (
            filtered.groupby("experiment_group")
            .agg(
                Orders=("order_id", "count"),
                GMV=("gmv", "sum"),
                AOV=("gmv", "mean")
            )
            .reset_index()
        )

        st.dataframe(
            experiment_data,
            use_container_width=True
        )

        st.caption(
            "This is an order-level summary. It is not a "
            "randomised experiment significance test."
        )


# =========================================================
# 22. FOOTER
# =========================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; padding:15px;">
        <p>🌙 ZIPPT0 NIGHT OWL</p>
        <p>Business Intelligence | Python | Streamlit | Plotly</p>
    </div>
    """,
    unsafe_allow_html=True
)
