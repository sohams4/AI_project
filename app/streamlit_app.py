# ==================================================
# DATAPILOT AI
# RETAIL BUSINESS INTELLIGENCE PLATFORM
# ==================================================

# ==================================================
# PART 1 - IMPORTS AND CONFIGURATION
# ==================================================

import sys
import uuid
import logging

from pathlib import Path
from datetime import datetime, timedelta
from io import BytesIO

import streamlit as st
import pandas as pd
import plotly.express as px

from sqlalchemy import text, bindparam

from openpyxl.styles import (
    Font,
    PatternFill,
    Border,
    Side,
    Alignment
)

# ==================================================
# PROJECT PATH
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# ==================================================
# PROJECT MODULES
# ==================================================

from database.db_connection import engine

from ai.question_processor import process_question

from database.chat_history import (
    save_conversation,
    load_conversations,
    delete_conversations
)

# ==================================================
# LOGGING
# ==================================================

logger = logging.getLogger(__name__)

# ==================================================
# STREAMLIT PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="DataPilot AI",
    page_icon="📊",
    layout="wide"
)

# ==================================================
# DATABASE TABLE
# ==================================================

TABLE_NAME = 'public."Assignment"'

# ==================================================
# GBP CURRENCY FORMATTING
# ==================================================

def format_gbp(value):

    if value is None or pd.isna(value):
        return "£0.00"

    return f"£{float(value):,.2f}"


# ==================================================
# REVENUE CHART FORMATTING
# ==================================================

def apply_gbp_chart_format(fig, axis="y"):

    if axis == "x":

        fig.update_xaxes(
            tickprefix="£",
            tickformat=",.2f",
            title_text="Revenue (£)"
        )

    else:

        fig.update_yaxes(
            tickprefix="£",
            tickformat=",.2f",
            title_text="Revenue (£)"
        )

    return fig


# ==================================================
# REVENUE DATAFRAME FORMATTING
# ==================================================

def format_revenue_dataframe(df):

    display_df = df.copy()

    for column in display_df.columns:

        if any(
            keyword in str(column).lower()
            for keyword in [
                "revenue",
                "sales_amount",
                "amount",
                "average_order_value",
                "unitprice"
            ]
        ):

            if pd.api.types.is_numeric_dtype(
                display_df[column]
            ):

                display_df[column] = (
                    display_df[column].apply(format_gbp)
                )

    return display_df


# ==================================================
# ENTERPRISE DASHBOARD STYLING
# ==================================================

st.markdown("""
<style>

.block-container {
    padding-top: 1.8rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

[data-testid="stMetric"] {
    background-color: var(--secondary-background-color);
    border: 1px solid rgba(128,128,128,0.20);
    padding: 20px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

[data-testid="stMetricLabel"] {
    font-size: 14px;
    font-weight: 600;
}

[data-testid="stMetricValue"] {
    font-size: 26px;
    font-weight: 700;
}

div[data-testid="stSidebar"] {
    border-right: 1px solid rgba(128,128,128,0.20);
}

div[data-testid="stPlotlyChart"] {
    border: 1px solid rgba(128,128,128,0.15);
    border-radius: 12px;
    padding: 8px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# PART 1 COMPLETE
# ==================================================
# ==================================================
# PART 2 - DATABASE AND DASHBOARD DATA
# ==================================================

# ==================================================
# LOAD DATABASE FILTER OPTIONS
# ==================================================

@st.cache_data(ttl=300)
def load_filter_options():

    with engine.connect() as connection:

        countries = pd.read_sql(
            text("""
                SELECT DISTINCT "Country"
                FROM public."Assignment"
                WHERE "Country" IS NOT NULL
                ORDER BY "Country"
            """),
            connection
        )

        products = pd.read_sql(
            text("""
                SELECT DISTINCT "StockCode"
                FROM public."Assignment"
                WHERE "StockCode" IS NOT NULL
                ORDER BY "StockCode"
            """),
            connection
        )

        dates = pd.read_sql(
            text("""
                SELECT
                    MIN("InvoiceDate") AS min_date,
                    MAX("InvoiceDate") AS max_date
                FROM public."Assignment"
            """),
            connection
        )

    return (
        countries["Country"].tolist(),
        products["StockCode"].tolist(),
        dates.iloc[0]["min_date"],
        dates.iloc[0]["max_date"]
    )


# ==================================================
# LOAD DASHBOARD DATA
# ==================================================

@st.cache_data(ttl=300)
def load_dashboard_data(
    selected_countries,
    selected_products,
    start_date,
    end_date
):

    if not selected_countries or not selected_products:
        return {
            name: pd.DataFrame()
            for name in [
                "overview",
                "countries",
                "products",
                "customers",
                "daily",
                "monthly"
            ]
        }

    parameters = {
        "start_date": start_date,
        "end_date": end_date,
        "countries": list(selected_countries),
        "products": list(selected_products)
    }

    base_filter = """
        FROM public."Assignment"
        WHERE "cancelled_invoice" = FALSE
          AND "invalid_price" = FALSE
          AND "Quantity" > 0
          AND "InvoiceDate" >= :start_date
          AND "InvoiceDate" < :end_date
          AND "Country" IN :countries
          AND "StockCode" IN :products
    """

    expanding = [
        bindparam("countries", expanding=True),
        bindparam("products", expanding=True)
    ]

    queries = {

        # BUSINESS OVERVIEW

        "overview": """
            SELECT

                COALESCE(
                    ROUND(
                        SUM("Quantity" * "UnitPrice"),
                        2
                    ),
                    0
                ) AS total_revenue,

                COUNT(
                    DISTINCT "InvoiceNo"
                ) AS total_invoices,

                COUNT(
                    DISTINCT "CustomerID"
                ) AS total_customers,

                COALESCE(
                    SUM("Quantity"),
                    0
                ) AS total_units,

                COALESCE(
                    ROUND(
                        SUM("Quantity" * "UnitPrice")
                        / NULLIF(
                            COUNT(DISTINCT "InvoiceNo"),
                            0
                        ),
                        2
                    ),
                    0
                ) AS average_order_value,

                COALESCE(
                    ROUND(
                        SUM("Quantity" * "UnitPrice")
                        / NULLIF(
                            COUNT(DISTINCT "CustomerID"),
                            0
                        ),
                        2
                    ),
                    0
                ) AS average_revenue_per_customer

            """ + base_filter,

        # COUNTRY REVENUE

        "countries": """
            SELECT

                "Country" AS country,

                ROUND(
                    SUM("Quantity" * "UnitPrice"),
                    2
                ) AS revenue

            """ + base_filter + """

            GROUP BY "Country"

            ORDER BY revenue DESC

            LIMIT 10
        """,

        # PRODUCT PERFORMANCE

        "products": """
            SELECT

                "StockCode" AS stockcode,

                COALESCE(
                    MAX(
                        NULLIF(
                            TRIM("Description"),
                            ''
                        )
                    ),
                    'Unknown Product'
                ) AS description,

                ROUND(
                    SUM("Quantity" * "UnitPrice"),
                    2
                ) AS revenue,

                SUM("Quantity") AS quantity_sold

            """ + base_filter + """

            GROUP BY "StockCode"

            ORDER BY revenue DESC

            LIMIT 10
        """,

        # CUSTOMER PERFORMANCE

        "customers": """
            SELECT

                "CustomerID" AS customerid,

                ROUND(
                    SUM("Quantity" * "UnitPrice"),
                    2
                ) AS revenue

            """ + base_filter + """

            AND "CustomerID" IS NOT NULL

            GROUP BY "CustomerID"

            ORDER BY revenue DESC

            LIMIT 10
        """,

        # DAILY REVENUE

        "daily": """
            SELECT

                DATE("InvoiceDate") AS day,

                ROUND(
                    SUM("Quantity" * "UnitPrice"),
                    2
                ) AS revenue

            """ + base_filter + """

            GROUP BY DATE("InvoiceDate")

            ORDER BY day
        """,

        # MONTHLY REVENUE

        "monthly": """
            SELECT

                DATE_TRUNC(
                    'month',
                    "InvoiceDate"
                ) AS month,

                ROUND(
                    SUM("Quantity" * "UnitPrice"),
                    2
                ) AS revenue

            """ + base_filter + """

            GROUP BY DATE_TRUNC(
                'month',
                "InvoiceDate"
            )

            ORDER BY month
        """
    }

    results = {}

    with engine.connect() as connection:

        for name, query in queries.items():

            statement = text(query).bindparams(
                *expanding
            )

            results[name] = pd.read_sql(
                statement,
                connection,
                params=parameters
            )

    return results


# ==================================================
# PART 2 COMPLETE
# ==================================================
# ==================================================
# PART 3 - AI ASSISTANT AND CHART GENERATION
# ==================================================

# ==================================================
# AI ASSISTANT PROCESSOR
# ==================================================

def run_ai_assistant(question):

    result = process_question(question)

    result_df = pd.DataFrame(
        [tuple(row) for row in result["results"]],
        columns=result["columns"]
    )

    return (
        result["sql"],
        result_df,
        result.get("answer", ""),
        None
    )


# ==================================================
# AUTOMATIC CHART GENERATION
# ==================================================

def display_chart(df):

    if df.empty or len(df.columns) < 2:

        st.info(
            "Not enough data to create a chart."
        )

        return

    df = df.copy()

    for column in df.columns:

        if not (
            pd.api.types.is_datetime64_any_dtype(
                df[column]
            )
            or pd.api.types.is_period_dtype(
                df[column]
            )
        ):

            converted = pd.to_numeric(
                df[column],
                errors="coerce"
            )

            if converted.notna().all():
                df[column] = converted

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    if not numeric_columns:

        st.info(
            "No numeric data available."
        )

        return

    x_column = df.columns[0]
    y_column = numeric_columns[0]

    if x_column == y_column:
        return

    # DATE-BASED LINE CHART

    if (
        pd.api.types.is_datetime64_any_dtype(
            df[x_column]
        )
        or pd.api.types.is_period_dtype(
            df[x_column]
        )
    ):

        fig = px.line(
            df,
            x=x_column,
            y=y_column,
            markers=True,
            template="plotly_white"
        )

    # CATEGORY-BASED BAR CHART

    else:

        fig = px.bar(
            df,
            x=x_column,
            y=y_column,
            color=y_column,
            template="plotly_white"
        )

    fig.update_layout(
        margin=dict(
            l=20,
            r=20,
            t=50,
            b=20
        ),
        hovermode="x unified"
    )

    # GBP FORMATTING

    if any(
        keyword in str(y_column).lower()
        for keyword in [
            "revenue",
            "sales_amount",
            "amount",
            "unitprice"
        ]
    ):

        apply_gbp_chart_format(
            fig,
            axis="y"
        )

        fig.update_traces(
            hovertemplate=(
                "%{x}<br>"
                "Revenue: £%{y:,.2f}"
                "<extra></extra>"
            )
        )

    st.plotly_chart(
        fig,
        width="stretch"
    )


# ==================================================
# PART 3 COMPLETE
# ==================================================
# ==================================================
# PART 4 - BUSINESS PERFORMANCE INSIGHTS
# ==================================================

def generate_business_insights(data, overview):

    insights = []
    recommendations = []

    revenue = float(
        overview["total_revenue"] or 0
    )

    invoices = int(
        overview["total_invoices"] or 0
    )

    customers = int(
        overview["total_customers"] or 0
    )

    units = int(
        overview["total_units"] or 0
    )

    country_df = data["countries"]
    product_df = data["products"]
    customer_df = data["customers"]
    daily_df = data["daily"]
    monthly_df = data["monthly"]

    # COUNTRY PERFORMANCE

    if not country_df.empty:

        top_country = country_df.iloc[0]

        insights.append(
            f"🌍 Top Country: {top_country['country']} "
            f"generated {format_gbp(top_country['revenue'])}."
        )

        if revenue > 0:

            share = (
                float(top_country["revenue"]) / revenue
            ) * 100

            insights.append(
                f"📊 Leading country contributes "
                f"{share:.1f}% of total revenue."
            )

            if share >= 70:

                recommendations.append(
                    "Consider expanding into other markets "
                    "to reduce geographical revenue concentration."
                )

    # PRODUCT PERFORMANCE

    if not product_df.empty:

        top_product = product_df.iloc[0]

        insights.append(
            f"🏆 Best Product: {top_product['description']} "
            f"generated {format_gbp(top_product['revenue'])}."
        )

        top_quantity = product_df.loc[
            product_df["quantity_sold"].idxmax()
        ]

        insights.append(
            f"📦 Most Purchased Product: "
            f"{top_quantity['description']} "
            f"with {int(top_quantity['quantity_sold']):,} units."
        )

        recommendations.append(
            "Monitor best-selling products and maintain "
            "sufficient inventory."
        )

    # CUSTOMER PERFORMANCE

    if not customer_df.empty:

        top_customer = customer_df.iloc[0]

        insights.append(
            f"👤 Top Customer: {top_customer['customerid']} "
            f"generated {format_gbp(top_customer['revenue'])}."
        )

        recommendations.append(
            "Consider loyalty rewards and personalized offers "
            "to retain high-value customers."
        )

    # DAILY PERFORMANCE

    if not daily_df.empty:

        daily_data = daily_df.copy()

        daily_data["day"] = pd.to_datetime(
            daily_data["day"]
        )

        best_day = daily_data.loc[
            daily_data["revenue"].idxmax()
        ]

        insights.append(
            f"📅 Best Sales Day: "
            f"{best_day['day'].strftime('%d %B %Y')} "
            f"with {format_gbp(best_day['revenue'])}."
        )

        insights.append(
            f"📈 Average Daily Revenue: "
            f"{format_gbp(daily_data['revenue'].mean())}."
        )

    # MONTHLY PERFORMANCE

    if len(monthly_df) >= 2:

        monthly_data = monthly_df.sort_values(
            "month"
        )

        first_month = float(
            monthly_data.iloc[0]["revenue"]
        )

        latest_month = float(
            monthly_data.iloc[-1]["revenue"]
        )

        if first_month != 0:

            growth = (
                (latest_month - first_month)
                / abs(first_month)
            ) * 100

            insights.append(
                f"📊 Revenue change between first and "
                f"last selected months: {growth:.1f}%."
            )

            if growth > 0:

                recommendations.append(
                    "Analyze the factors contributing "
                    "to monthly revenue growth."
                )

            elif growth < 0:

                recommendations.append(
                    "Investigate declining revenue and review "
                    "pricing, demand and marketing activity."
                )

    # OVERALL BUSINESS PERFORMANCE

    insights.append(
        f"💰 Total Business Revenue: {format_gbp(revenue)} "
        f"across {invoices:,} invoices."
    )

    insights.append(
        f"👥 Customer Base: {customers:,} customers "
        f"purchased {units:,} units."
    )

    if revenue <= 0:

        recommendations.append(
            "Review selected dates, countries and products."
        )

    # REMOVE DUPLICATES

    recommendations = list(
        dict.fromkeys(recommendations)
    )

    return insights, recommendations


# ==================================================
# PART 4 COMPLETE
# ==================================================
# ==================================================
# PART 5 - EXCEL REPORT GENERATOR
# ==================================================

def generate_excel_report(data, kpi):

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        # EXECUTIVE SUMMARY

        summary = pd.DataFrame({

            "Metric": [
                "Total Revenue",
                "Total Invoices",
                "Total Customers",
                "Units Sold",
                "Average Order Value",
                "Revenue per Customer"
            ],

            "Value": [

                float(kpi["total_revenue"] or 0),

                int(kpi["total_invoices"] or 0),

                int(kpi["total_customers"] or 0),

                int(kpi["total_units"] or 0),

                float(kpi["average_order_value"] or 0),

                float(
                    kpi["average_revenue_per_customer"] or 0
                )
            ]
        })

        summary.to_excel(
            writer,
            sheet_name="Executive Summary",
            index=False
        )

        # OTHER REPORT SHEETS

        data["countries"].to_excel(
            writer,
            sheet_name="Country Revenue",
            index=False
        )

        data["products"].to_excel(
            writer,
            sheet_name="Product Performance",
            index=False
        )

        data["customers"].to_excel(
            writer,
            sheet_name="Customer Revenue",
            index=False
        )

        data["daily"].to_excel(
            writer,
            sheet_name="Daily Revenue",
            index=False
        )

        data["monthly"].to_excel(
            writer,
            sheet_name="Monthly Revenue",
            index=False
        )

        # PROFESSIONAL FORMATTING

        currency_format = '"£"#,##0.00'
        integer_format = "#,##0"

        header_fill = PatternFill(
            fill_type="solid",
            fgColor="17365D"
        )

        header_font = Font(
            bold=True,
            color="FFFFFF"
        )

        thin_border = Border(
            bottom=Side(
                style="thin",
                color="D9E2F3"
            )
        )

        currency_columns = {

            "Country Revenue": ["B"],

            "Product Performance": ["C"],

            "Customer Revenue": ["B"],

            "Daily Revenue": ["B"],

            "Monthly Revenue": ["B"]
        }
        # FORMAT WORKSHEETS

        for sheet_name, worksheet in writer.sheets.items():

            worksheet.freeze_panes = "A2"

            worksheet.auto_filter.ref = (
                worksheet.dimensions
            )

            # HEADER FORMATTING

            for cell in worksheet[1]:

                cell.fill = header_fill

                cell.font = header_font

                cell.alignment = Alignment(
                    horizontal="center"
                )

            # COLUMN WIDTHS

            for column_cells in worksheet.columns:

                max_length = max(
                    len(str(cell.value or ""))
                    for cell in column_cells
                )

                column_letter = (
                    column_cells[0].column_letter
                )

                worksheet.column_dimensions[
                    column_letter
                ].width = min(
                    max_length + 4,
                    35
                )

                       # EXECUTIVE SUMMARY FORMATTING

            if sheet_name == "Executive Summary":

                # Currency metrics
                for row in [2, 6, 7]:

                    worksheet[
                        f"B{row}"
                    ].number_format = currency_format

                # Integer metrics
                for row in [3, 4, 5]:

                    worksheet[
                        f"B{row}"
                    ].number_format = integer_format

            # OTHER WORKSHEET CURRENCY FORMATTING

            else:

                for column_letter in currency_columns.get(
                    sheet_name,
                    []
                ):

                    for row in range(
                        2,
                        worksheet.max_row + 1
                    ):

                        worksheet[
                            f"{column_letter}{row}"
                        ].number_format = currency_format

            # ROW FORMATTING

            for row in worksheet.iter_rows(
                min_row=2
            ):

                for cell in row:

                    cell.border = thin_border

    output.seek(0)

    return output.getvalue()


# ==================================================
# PART 5 COMPLETE
# ==================================================
# ==================================================
# PART 6 - APPLICATION HEADER AND NAVIGATION
# ==================================================

st.title("📊 DataPilot AI")

st.subheader(
    "AI-Powered Retail Business Intelligence"
)

st.markdown("""
Explore retail sales, monitor business performance,
analyze customers and products, and ask questions
using natural language.
""")

st.divider()


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("📊 DataPilot AI")

page = st.sidebar.radio(
    "Navigation",
    [
        "Business Dashboard",
        "AI Analytics Assistant"
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "PostgreSQL | Python | Streamlit | AI Analytics"
)


# ==================================================
# DATABASE CONNECTION STATUS
# ==================================================

try:

    with engine.connect() as connection:

        connection.execute(
            text("SELECT 1")
        )

    st.sidebar.success(
        "Database Connected"
    )

except Exception:

    logger.exception(
        "Database connection failed."
    )

    st.sidebar.error(
        "Database Connection Failed"
    )

    st.error(
        "Unable to connect to PostgreSQL. "
        "Check your database configuration."
    )

    st.stop()


# ==================================================
# AI CHAT SESSION INITIALIZATION
# ==================================================

# PERSIST CHAT SESSION USING URL

if "session_id" not in st.session_state:

    session_id = st.query_params.get("session_id")

    if not session_id:
        session_id = str(uuid.uuid4())
        st.query_params["session_id"] = session_id

    st.session_state.session_id = str(session_id)


if "chat_history" not in st.session_state:

    stored_history = load_conversations(
        st.session_state.session_id
    )

    st.session_state.chat_history = [

        {
            "question": chat["question"],
            "sql": chat.get("generated_sql", ""),
            "results": pd.DataFrame(),
            "answer": chat.get("answer", ""),
            "error": None
        }

        for chat in stored_history
    ]


if "chat_question" not in st.session_state:

    st.session_state.chat_question = ""


# ==================================================
# BUSINESS DASHBOARD
# ==================================================

if page == "Business Dashboard":

    st.header(
        "📈 Business Performance Dashboard"
    )

    st.write(
        "Monitor retail business performance "
        "and explore your sales data."
    )

    # LOAD FILTER OPTIONS

    try:

        (
            countries,
            products,
            min_date,
            max_date
        ) = load_filter_options()

    except Exception:

        logger.exception(
            "Unable to load dashboard filter options."
        )

        st.error(
            "Unable to load dashboard data. "
            "Please check your database connection."
        )

        st.stop()

    if not countries or not products or pd.isna(min_date) or pd.isna(max_date):

        st.warning(
            "No dashboard data is available in the selected database."
        )

        st.stop()

    # SIDEBAR FILTERS

    st.sidebar.subheader(
        "🔎 Dashboard Filters"
    )

    selected_countries = st.sidebar.multiselect(
        "Select Countries",
        options=countries,
        default=countries
    )

    selected_products = st.sidebar.multiselect(
        "Select Products",
        options=products,
        default=products
    )

    min_date = pd.to_datetime(min_date).date()
    max_date = pd.to_datetime(max_date).date()

    selected_dates = st.sidebar.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if st.sidebar.button(
        "🔄 Refresh Dashboard",
        use_container_width=True
    ):

        load_filter_options.clear()
        load_dashboard_data.clear()

        st.rerun()

    # DATE VALIDATION

    if len(selected_dates) != 2:

        st.info(
            "Please select both a start date and an end date."
        )

        st.stop()

    start_date, end_date = selected_dates

    if start_date > end_date:

        st.warning(
            "Start date cannot be later than end date."
        )

        st.stop()

    # EMPTY FILTER VALIDATION

    if not selected_countries or not selected_products:

        st.warning(
            "Please select at least one country and one product."
        )

        st.stop()

    # END DATE IS EXCLUSIVE IN SQL

    start_datetime = datetime.combine(
        start_date,
        datetime.min.time()
    )

    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        datetime.min.time()
    )

    # LOAD DASHBOARD DATA

    try:

        with st.spinner(
            "Loading business dashboard..."
        ):

            dashboard_data = load_dashboard_data(
                selected_countries,
                selected_products,
                start_datetime,
                end_datetime
            )

    except Exception:

        logger.exception(
            "Dashboard data loading failed."
        )

        st.error(
            "Unable to load dashboard information. "
            "Please try refreshing the dashboard."
        )

        st.stop()

    overview_df = dashboard_data["overview"]

    if overview_df.empty:

        st.warning(
            "No business data found for the selected filters."
        )

        st.stop()

    overview = overview_df.iloc[0].to_dict()

    # ==================================================
    # BUSINESS OVERVIEW KPIs
    # ==================================================

    st.subheader(
        "💼 Business Overview"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "💰 Total Revenue",
        format_gbp(overview["total_revenue"])
    )

    col2.metric(
        "🧾 Total Invoices",
        f"{int(overview['total_invoices']):,}"
    )

    col3.metric(
        "👥 Total Customers",
        f"{int(overview['total_customers']):,}"
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "📦 Units Sold",
        f"{int(overview['total_units']):,}"
    )

    col5.metric(
        "🛒 Average Order Value",
        format_gbp(overview["average_order_value"])
    )

    col6.metric(
        "👤 Revenue per Customer",
        format_gbp(overview["average_revenue_per_customer"])
    )

    st.divider()

    # ==================================================
    # COUNTRY PERFORMANCE
    # ==================================================

    st.subheader(
        "🌍 Top 10 Countries by Revenue"
    )

    country_df = dashboard_data["countries"]

    if not country_df.empty:

        fig_country = px.bar(
            country_df,
            x="country",
            y="revenue",
            color="revenue",
            template="plotly_white",
            labels={
                "country": "Country",
                "revenue": "Revenue (£)"
            }
        )

        apply_gbp_chart_format(
            fig_country,
            axis="y"
        )

        st.plotly_chart(
            fig_country,
            width="stretch"
        )

        st.dataframe(
            format_revenue_dataframe(country_df),
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No country revenue data available."
        )

    st.divider()

    # ==================================================
    # PRODUCT PERFORMANCE
    # ==================================================

    st.subheader(
        "🏆 Top 10 Products by Revenue"
    )

    product_df = dashboard_data["products"]

    if not product_df.empty:

        fig_product = px.bar(
            product_df.sort_values(
                "revenue",
                ascending=True
            ),
            x="revenue",
            y="description",
            orientation="h",
            color="revenue",
            template="plotly_white",
            labels={
                "revenue": "Revenue (£)",
                "description": "Product"
            }
        )

        apply_gbp_chart_format(
            fig_product,
            axis="x"
        )

        st.plotly_chart(
            fig_product,
            width="stretch"
        )

        st.dataframe(
            format_revenue_dataframe(product_df),
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No product performance data available."
        )

    st.divider()

    # ==================================================
    # CUSTOMER PERFORMANCE
    # ==================================================

    st.subheader(
        "👤 Top 10 Customers by Revenue"
    )

    customer_df = dashboard_data["customers"]

    if not customer_df.empty:

        fig_customer = px.bar(
            customer_df,
            x="customerid",
            y="revenue",
            color="revenue",
            template="plotly_white",
            labels={
                "customerid": "Customer ID",
                "revenue": "Revenue (£)"
            }
        )

        apply_gbp_chart_format(
            fig_customer,
            axis="y"
        )

        st.plotly_chart(
            fig_customer,
            width="stretch"
        )

        st.dataframe(
            format_revenue_dataframe(customer_df),
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No customer performance data available."
        )

    st.divider()

    # ==================================================
    # DAILY REVENUE TREND
    # ==================================================

    st.subheader(
        "📅 Daily Revenue Trend"
    )

    daily_df = dashboard_data["daily"]

    if not daily_df.empty:

        fig_daily = px.line(
            daily_df,
            x="day",
            y="revenue",
            markers=True,
            template="plotly_white",
            labels={
                "day": "Date",
                "revenue": "Revenue (£)"
            }
        )

        apply_gbp_chart_format(
            fig_daily,
            axis="y"
        )

        st.plotly_chart(
            fig_daily,
            width="stretch"
        )

    else:

        st.info(
            "No daily revenue data available."
        )

    st.divider()

    # ==================================================
    # MONTHLY REVENUE TREND
    # ==================================================

    st.subheader(
        "📊 Monthly Revenue Trend"
    )

    monthly_df = dashboard_data["monthly"]

    if not monthly_df.empty:

        fig_monthly = px.line(
            monthly_df,
            x="month",
            y="revenue",
            markers=True,
            template="plotly_white",
            labels={
                "month": "Month",
                "revenue": "Revenue (£)"
            }
        )

        apply_gbp_chart_format(
            fig_monthly,
            axis="y"
        )

        st.plotly_chart(
            fig_monthly,
            width="stretch"
        )

    else:

        st.info(
            "No monthly revenue data available."
        )

    st.divider()

    # ==================================================
    # BUSINESS INSIGHTS
    # ==================================================

    st.subheader(
        "🧠 Business Performance Insights"
    )

    insights, recommendations = generate_business_insights(
        dashboard_data,
        overview
    )

    for insight in insights:

        st.markdown(
            f"- {insight}"
        )

    st.divider()

    # ==================================================
    # BUSINESS RECOMMENDATIONS
    # ==================================================

    st.subheader(
        "💡 Business Recommendations"
    )

    for recommendation in recommendations:

        st.markdown(
            f"- {recommendation}"
        )

    st.divider()

    # ==================================================
    # EXECUTIVE SUMMARY
    # ==================================================

    st.subheader(
        "📋 Executive Summary"
    )

    st.markdown(
        f"""
        The selected retail data generated **{format_gbp(overview['total_revenue'])}**
        across **{int(overview['total_invoices']):,} invoices**.

        The business served **{int(overview['total_customers']):,} customers**
        and sold **{int(overview['total_units']):,} units**.

        Average order value was
        **{format_gbp(overview['average_order_value'])}**.
        """
    )

    st.divider()

    # ==================================================
    # CSV DASHBOARD EXPORT
    # ==================================================

    st.subheader(
        "📥 Export Dashboard Data"
    )

    export_df = dashboard_data["countries"].copy()

    st.download_button(
        "⬇️ Download Country Revenue CSV",
        data=export_df.to_csv(
            index=False
        ).encode("utf-8"),
        file_name="datapilot_country_revenue.csv",
        mime="text/csv"
    )

    # ==================================================
    # EXCEL DASHBOARD EXPORT
    # ==================================================

    excel_data = generate_excel_report(
        dashboard_data,
        overview
    )

    st.download_button(
        "📊 Download Complete Excel Report",
        data=excel_data,
        file_name="datapilot_business_report.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )


# ==================================================
# PART 6 COMPLETE
# ==================================================
# ==================================================
# PART 7 - AI ANALYTICS ASSISTANT
# ==================================================

elif page == "AI Analytics Assistant":

    st.header(
        "🤖 DataPilot AI Assistant"
    )

    st.write(
        "Your intelligent retail business analytics assistant."
    )

    st.caption(
        "Powered by Gemini AI, PostgreSQL and SQL Analytics"
    )

    # ==================================================
    # CHAT HEADER
    # ==================================================

    col1, col2 = st.columns([5, 1])

    with col1:

        st.subheader(
            "💬 Conversation"
        )

    with col2:

        if st.button(
            "🗑️ Clear Chat",
            use_container_width=True
        ):

            try:

                delete_conversations(
                    st.session_state.session_id
                )

                st.session_state.chat_history = []

                st.session_state.chat_question = ""

                st.success(
                    "Conversation history cleared."
                )

                st.rerun()

            except Exception:

                logger.exception(
                    "Unable to clear conversation history."
                )

                st.error(
                    "Unable to clear chat history."
                )

    st.divider()

    # ==================================================
    # DISPLAY CHAT HISTORY
    # ==================================================

    for index, chat in enumerate(
        st.session_state.chat_history
    ):

        with st.chat_message("user"):

            st.markdown(
                chat.get("question", "")
            )

        with st.chat_message("assistant"):

            if chat.get("error"):

                st.error(
                    chat["error"]
                )

            else:

                st.markdown(
                    chat.get("answer", "")
                )

                # GENERATED SQL

                with st.expander(
                    "View Generated SQL"
                ):

                    st.code(
                        chat.get("sql", ""),
                        language="sql"
                    )

                # QUERY RESULTS

                result_df = chat.get(
                    "results",
                    pd.DataFrame()
                )

                if not isinstance(result_df, pd.DataFrame):

                    result_df = pd.DataFrame(
                        result_df
                    )

                st.subheader(
                    "📋 Query Results"
                )

                if not result_df.empty:

                    currency_columns = [

                        column

                        for column in result_df.columns

                        if any(
                            keyword in str(column).lower()

                            for keyword in [
                                "revenue",
                                "sales_amount",
                                "average_order_value",
                                "unitprice",
                                "amount"
                            ]
                        )

                        and pd.api.types.is_numeric_dtype(
                            result_df[column]
                        )
                    ]

                    if currency_columns:

                        st.dataframe(
                            result_df.style.format({

                                column: "£{:,.2f}"

                                for column in currency_columns

                            }),
                            width="stretch",
                            hide_index=True
                        )

                    else:

                        st.dataframe(
                            result_df,
                            width="stretch",
                            hide_index=True
                        )

                    # CSV DOWNLOAD

                    st.download_button(
                        "⬇️ Download CSV",

                        data=result_df.to_csv(
                            index=False
                        ).encode("utf-8"),

                        file_name=(
                            f"datapilot_result_{index + 1}.csv"
                        ),

                        mime="text/csv",

                        key=f"chat_download_{index}"
                    )

                    # VISUALIZATION

                    if len(result_df.columns) >= 2:

                        st.subheader(
                            "📊 Visualization"
                        )
			                    # VISUALIZATION

                    if len(result_df.columns) >= 2:

                        st.subheader("📊 Visualization")

                        st.write(
                            "DEBUG COLUMNS:",
                            result_df.columns.tolist()
                        )

                        st.write(
                            "DEBUG DTYPES:",
                            result_df.dtypes.astype(str).to_dict()
                        )

                        st.write(
                            "DEBUG DATA:",
                            result_df.head()
                        )

                        display_chart(result_df)

                else:

                    st.caption(
                        "Query results are not stored in "
                        "the conversation history database. "
                        "Ask the question again to regenerate them."
                    )

    st.divider()

    # ==================================================
    # SUGGESTED QUESTIONS
    # ==================================================

    st.subheader(
        "💡 Suggested Questions"
    )

    examples = [

        "What is the valid sales revenue?",

        "Which are the top 10 countries by valid sales revenue?",

        "Show me the top 10 products by sales revenue.",

        "Who are the top 10 customers by valid sales revenue?",

        "Show me the monthly valid sales revenue trend.",

        "How many returned transactions are there?"

    ]

    selected_question = st.selectbox(
        "Choose a business question",
        ["Select a question"] + examples
    )

    # ==================================================
    # QUESTION INPUT
    # ==================================================

    with st.form(
        "ai_chat_form",
        clear_on_submit=True
    ):

        question = st.text_input(
            "Ask DataPilot AI",

            placeholder="Ask your business question..."
        )

        submitted = st.form_submit_button(
            "🚀 Ask DataPilot",
            type="primary"
        )

    # ==================================================
    # PROCESS QUESTION
    # ==================================================

    if submitted:

        final_question = (

            question.strip()

            if question.strip()

            else (

                selected_question

                if selected_question != "Select a question"

                else ""

            )
        )

        if not final_question:

            st.warning(
                "Please enter a business question."
            )

        else:

            with st.spinner(
                "DataPilot AI is analyzing your question..."
            ):

                try:

                    (
                        sql_query,
                        result_df,
                        answer,
                        error
                    ) = run_ai_assistant(
                        final_question
                    )

                    if error:

                        raise RuntimeError(
                            str(error)
                        )

                    # SAVE TO DATABASE

                    save_conversation(
                        st.session_state.session_id,
                        final_question,
                        answer or "",
                        sql_query or ""
                    )

                    # ADD TO SESSION HISTORY

                    st.session_state.chat_history.append({

                        "question": final_question,

                        "sql": sql_query or "",

                        "results": result_df,

                        "answer": answer or "",

                        "error": None

                    })

                    st.rerun()

                except Exception as error:

                    logger.exception(
                        "AI Assistant request failed."
                    )

                    st.session_state.chat_history.append({

                        "question": final_question,

                        "sql": "",

                        "results": pd.DataFrame(),

                        "answer": "",

                        "error": str(error)

                    })

                    st.rerun()

    # ==================================================
    # CHAT STATISTICS
    # ==================================================

    st.caption(
        f"Total conversations: "
        f"{len(st.session_state.chat_history)}"
    )


# ==================================================
# APPLICATION FOOTER
# ==================================================

st.divider()

st.caption(
    "DataPilot AI | Retail Business Intelligence Platform"
)

st.caption(
    "Powered by Python, PostgreSQL, Gemini AI and Streamlit"
)

# ==================================================
# END OF DATAPILOT AI APPLICATION
# ==================================================