import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from pathlib import Path

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Tata Play Analytics Dashboard",
    page_icon="📺",
    layout="wide"
)

st.title("📺 Tata Play Business Analytics Dashboard")
st.caption("Customer | Revenue | Subscription | Support Analytics")

# ==========================================
# 2. DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "data" / "processed" / "tata_play.db"


def load_data():

    if not DB_PATH.exists():
        st.error("Database file not found!")
        st.code(str(DB_PATH))
        st.stop()

    try:
        with sqlite3.connect(str(DB_PATH)) as conn:

            subscribers = pd.read_sql_query(
                "SELECT * FROM subscribers", conn
            )

            recharges = pd.read_sql_query(
                "SELECT * FROM recharges", conn
            )

            plans = pd.read_sql_query(
                "SELECT * FROM plans", conn
            )

            tickets = pd.read_sql_query(
                "SELECT * FROM tickets", conn
            )

        return subscribers, recharges, plans, tickets

    except Exception as e:
        st.error(f"Database error: {e}")
        st.stop()


subscribers, recharges, plans, tickets = load_data()

st.success("✅ Database connected successfully!")

# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================

def find_column(df, candidates):

    lookup = {
        col.lower().strip(): col
        for col in df.columns
    }

    for candidate in candidates:

        if candidate.lower() in lookup:
            return lookup[candidate.lower()]

    return None


def prepare_data(df):

    df = df.copy()

    for col in df.columns:

        if (
            pd.api.types.is_object_dtype(df[col].dtype)
            or isinstance(df[col].dtype, pd.StringDtype)
        ):

            df[col] = df[col].astype("string").str.strip()

    return df


# ==========================================
# 4. DATA PREPARATION
# ==========================================

subscribers = prepare_data(subscribers)
recharges = prepare_data(recharges)
plans = prepare_data(plans)
tickets = prepare_data(tickets)

# Identify actual database columns

subscriber_id_col = find_column(
    subscribers,
    ["subscriber_id", "customer_id", "user_id"]
)

city_col = find_column(
    subscribers,
    ["city", "location"]
)

subscriber_status_col = find_column(
    subscribers,
    ["status", "subscriber_status", "subscription_status"]
)

plan_id_col = find_column(
    subscribers,
    ["plan_id"]
)

recharge_subscriber_col = find_column(
    recharges,
    ["subscriber_id", "customer_id", "user_id"]
)

recharge_date_col = find_column(
    recharges,
    ["recharge_date", "date"]
)

# Your actual database column is amount_inr

recharge_amount_col = find_column(
    recharges,
    ["amount_inr", "amount", "recharge_amount"]
)

recharge_status_col = find_column(
    recharges,
    ["status", "recharge_status"]
)

ticket_subscriber_col = find_column(
    tickets,
    ["subscriber_id", "customer_id", "user_id"]
)

ticket_status_col = find_column(
    tickets,
    ["status", "ticket_status"]
)

ticket_category_col = find_column(
    tickets,
    ["category", "issue_type", "ticket_category", "type"]
)

# Convert recharge amount to numeric

if recharge_amount_col:

    recharges[recharge_amount_col] = pd.to_numeric(
        recharges[recharge_amount_col],
        errors="coerce"
    ).fillna(0)

# Convert recharge dates

if recharge_date_col:

    recharges[recharge_date_col] = pd.to_datetime(
        recharges[recharge_date_col],
        errors="coerce"
    )

# ==========================================
# 5. SIDEBAR FILTERS
# ==========================================

st.sidebar.title("🎛️ Dashboard Filters")

if city_col:

    cities = sorted(
        subscribers[city_col].dropna().unique().tolist()
    )

    selected_cities = st.sidebar.multiselect(
        "Select City",
        cities,
        default=cities
    )

    filtered_subscribers = subscribers[
        subscribers[city_col].isin(selected_cities)
    ]

else:

    filtered_subscribers = subscribers.copy()

    st.sidebar.info("City column unavailable.")


# Filter related tables using subscriber IDs

if subscriber_id_col and recharge_subscriber_col:

    selected_ids = filtered_subscribers[
        subscriber_id_col
    ].dropna().unique()

    filtered_recharges = recharges[
        recharges[recharge_subscriber_col].isin(selected_ids)
    ]

else:

    filtered_recharges = recharges.copy()


if subscriber_id_col and ticket_subscriber_col:

    selected_ids = filtered_subscribers[
        subscriber_id_col
    ].dropna().unique()

    filtered_tickets = tickets[
        tickets[ticket_subscriber_col].isin(selected_ids)
    ]

else:

    filtered_tickets = tickets.copy()


# ==========================================
# 6. BUSINESS OVERVIEW
# ==========================================

st.header("📊 Business Overview")

total_subscribers = len(filtered_subscribers)

if subscriber_status_col:

    status_values = (
        filtered_subscribers[subscriber_status_col]
        .astype(str)
        .str.lower()
        .str.strip()
    )

    active_count = status_values.eq("active").sum()

    churn_count = status_values.isin(
        ["churned", "inactive"]
    ).sum()

else:

    active_count = 0
    churn_count = 0


if recharge_amount_col:

    total_revenue = filtered_recharges[
        recharge_amount_col
    ].sum()

else:

    total_revenue = 0


total_tickets = len(filtered_tickets)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Subscribers",
    f"{total_subscribers:,}"
)

col2.metric(
    "Active Subscribers",
    f"{active_count:,}"
)

col3.metric(
    "Total Revenue",
    f"₹{total_revenue:,.2f}"
)

col4.metric(
    "Support Tickets",
    f"{total_tickets:,}"
)


# ==========================================
# 7. CUSTOMER CHURN ANALYSIS
# ==========================================

st.header("📉 Customer Churn Analysis")

if subscriber_status_col:

    churn_data = (
        filtered_subscribers[
            subscriber_status_col
        ]
        .fillna("Unknown")
        .value_counts()
        .reset_index()
    )

    churn_data.columns = ["Status", "Count"]

    col1, col2 = st.columns(2)

    with col1:

        fig = px.pie(
            churn_data,
            names="Status",
            values="Count",
            hole=0.4,
            title="Subscriber Status Distribution"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with col2:

        fig = px.bar(
            churn_data,
            x="Status",
            y="Count",
            color="Status",
            title="Customer Status Overview",
            text="Count"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    if total_subscribers > 0:

        churn_rate = (
            churn_count / total_subscribers
        ) * 100

        st.metric(
            "Churn Rate",
            f"{churn_rate:.2f}%"
        )

else:

    st.info("Subscriber status column not available.")


# ==========================================
# 8. CITY-WISE ANALYSIS
# ==========================================

st.header("🏙️ City-wise Subscriber Analysis")

if city_col:

    city_data = (
        filtered_subscribers[city_col]
        .value_counts()
        .reset_index()
    )

    city_data.columns = ["City", "Subscribers"]

    fig = px.bar(
        city_data,
        x="City",
        y="Subscribers",
        color="City",
        title="Subscribers by City",
        text="Subscribers"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

else:

    st.info("City information unavailable.")


# ==========================================
# 9. SUBSCRIPTION PLAN ANALYSIS
# ==========================================

st.header("📦 Subscription Plan Analysis")

plan_name_col = find_column(
    plans,
    ["plan_name", "name", "plan_type"]
)

plans_id_col = find_column(
    plans,
    ["plan_id"]
)

if plan_id_col and plans_id_col:

    plan_data = filtered_subscribers.merge(
        plans,
        left_on=plan_id_col,
        right_on=plans_id_col,
        how="left",
        suffixes=("", "_plan")
    )

    merged_plan_name_col = find_column(
        plan_data,
        ["plan_name", "name", "plan_type"]
    )

    if merged_plan_name_col:

        plan_counts = (
            plan_data[merged_plan_name_col]
            .fillna("Unknown")
            .value_counts()
            .reset_index()
        )

        plan_counts.columns = [
            "Plan",
            "Subscribers"
        ]

        fig = px.bar(
            plan_counts,
            x="Plan",
            y="Subscribers",
            color="Plan",
            title="Subscribers by Subscription Plan",
            text="Subscribers"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    else:

        st.info("Plan name column not found.")

else:

    st.info("Plan ID information unavailable.")


# ==========================================
# 10. REVENUE ANALYSIS
# ==========================================

st.header("💰 Revenue Analysis")

if recharge_amount_col:

    col1, col2 = st.columns(2)

    with col1:

        fig = px.histogram(
            filtered_recharges,
            x=recharge_amount_col,
            nbins=20,
            title="Recharge Amount Distribution",
            labels={
                recharge_amount_col: "Recharge Amount (INR)"
            }
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with col2:

        if recharge_subscriber_col:

            revenue_by_subscriber = (
                filtered_recharges
                .groupby(recharge_subscriber_col)[
                    recharge_amount_col
                ]
                .sum()
                .reset_index()
                .sort_values(
                    by=recharge_amount_col,
                    ascending=False
                )
                .head(15)
            )

            fig = px.bar(
                revenue_by_subscriber,
                x=recharge_subscriber_col,
                y=recharge_amount_col,
                title="Top 15 Subscribers by Revenue",
                labels={
                    recharge_amount_col: "Revenue (INR)",
                    recharge_subscriber_col: "Subscriber ID"
                }
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

else:

    st.info("Recharge amount column unavailable.")


# ==========================================
# 11. RECHARGE TREND ANALYSIS
# ==========================================

st.header("📈 Recharge Trends")

if recharge_date_col and recharge_amount_col:

    recharge_trend = filtered_recharges.copy()

    recharge_trend = recharge_trend.dropna(
        subset=[recharge_date_col]
    )

    if not recharge_trend.empty:

        recharge_trend["Month"] = (
            recharge_trend[recharge_date_col]
            .dt.to_period("M")
            .astype(str)
        )

        monthly_revenue = (
            recharge_trend
            .groupby("Month")[recharge_amount_col]
            .sum()
            .reset_index()
        )

        fig = px.line(
            monthly_revenue,
            x="Month",
            y=recharge_amount_col,
            markers=True,
            title="Monthly Recharge Revenue",
            labels={
                recharge_amount_col: "Revenue (INR)",
                "Month": "Month"
            }
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        monthly_count = (
            recharge_trend
            .groupby("Month")
            .size()
            .reset_index(name="Recharge Count")
        )

        fig = px.bar(
            monthly_count,
            x="Month",
            y="Recharge Count",
            title="Monthly Recharge Count"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    else:

        st.info("No valid recharge dates available.")

else:

    st.info("Recharge date or amount column unavailable.")


# ==========================================
# 12. RECHARGE STATUS ANALYSIS
# ==========================================

st.header("💳 Recharge Status Analysis")

if recharge_status_col:

    recharge_status = (
        filtered_recharges[recharge_status_col]
        .fillna("Unknown")
        .value_counts()
        .reset_index()
    )

    recharge_status.columns = [
        "Recharge Status",
        "Count"
    ]

    fig = px.pie(
        recharge_status,
        names="Recharge Status",
        values="Count",
        title="Recharge Status Distribution",
        hole=0.4
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )


# ==========================================
# 13. CUSTOMER SUPPORT ANALYSIS
# ==========================================

st.header("🎧 Customer Support Analysis")

if not filtered_tickets.empty:

    col1, col2 = st.columns(2)

    with col1:

        if ticket_status_col:

            ticket_status = (
                filtered_tickets[ticket_status_col]
                .fillna("Unknown")
                .value_counts()
                .reset_index()
            )

            ticket_status.columns = [
                "Status",
                "Count"
            ]

            fig = px.pie(
                ticket_status,
                names="Status",
                values="Count",
                title="Support Ticket Status",
                hole=0.4
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

    with col2:

        if ticket_category_col:

            ticket_category = (
                filtered_tickets[ticket_category_col]
                .fillna("Unknown")
                .value_counts()
                .reset_index()
            )

            ticket_category.columns = [
                "Category",
                "Count"
            ]

            fig = px.bar(
                ticket_category,
                x="Category",
                y="Count",
                color="Category",
                title="Tickets by Category",
                text="Count"
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

else:

    st.info("No support tickets available for selected cities.")


# ==========================================
# 14. CUSTOMER DETAILS
# ==========================================

st.header("👥 Customer Details")

st.dataframe(
    filtered_subscribers,
    width="stretch",
    hide_index=True
)


# ==========================================
# 15. DATABASE PREVIEW
# ==========================================

with st.expander("🗄️ View Database Tables"):

    st.subheader("Subscribers")
    st.dataframe(
        subscribers,
        width="stretch"
    )

    st.subheader("Recharges")
    st.dataframe(
        recharges,
        width="stretch"
    )

    st.subheader("Subscription Plans")
    st.dataframe(
        plans,
        width="stretch"
    )

    st.subheader("Support Tickets")
    st.dataframe(
        tickets,
        width="stretch"
    )


# ==========================================
# 16. DATABASE INFORMATION
# ==========================================

with st.expander("Database Information"):

    st.write("Database location:")
    st.code(str(DB_PATH))

    st.write("Subscribers columns:")
    st.write(subscribers.columns.tolist())

    st.write("Recharges columns:")
    st.write(recharges.columns.tolist())

    st.write("Plans columns:")
    st.write(plans.columns.tolist())

    st.write("Tickets columns:")
    st.write(tickets.columns.tolist())


# ==========================================
# 17. FOOTER
# ==========================================

st.divider()

st.markdown(
    """
    <div style="text-align:center">
        <h4>Tata Play Business Analytics Dashboard</h4>
        <p>Built using Python | SQL | Streamlit | Plotly</p>
        <p>Capstone Project - 2026</p>
    </div>
    """,
    unsafe_allow_html=True
)
