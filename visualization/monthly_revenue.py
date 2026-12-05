
import pandas as pd
import matplotlib.pyplot as plt

from sqlalchemy import text
from database.db_connection import engine


def get_monthly_revenue():

    query = text("""
        SELECT
            DATE_TRUNC('month', invoicedate) AS month,
            SUM(quantity * unitprice) AS revenue
        FROM public.online_retail
        WHERE cancelled_invoice = FALSE
          AND invalid_price = FALSE
          AND quantity > 0
        GROUP BY DATE_TRUNC('month', invoicedate)
        ORDER BY month
    """)

    df = pd.read_sql(query, engine)

    return df


def create_monthly_chart(df):

    df["month"] = pd.to_datetime(df["month"])

    plt.figure(figsize=(13, 6))

    plt.plot(
        df["month"],
        df["revenue"],
        marker="o",
        color="steelblue",
        linewidth=2
    )

    plt.title(
        "Monthly Revenue Trend",
        fontsize=16,
        fontweight="bold"
    )

    plt.xlabel("Month", fontsize=12)
    plt.ylabel("Revenue (£)", fontsize=12)

    plt.xticks(rotation=45)

    plt.grid(
        True,
        linestyle="--",
        alpha=0.4
    )

    plt.tight_layout()

    plt.savefig(
        "visualization/monthly_revenue.png",
        dpi=300
    )

    print("\nMonthly revenue chart saved successfully!")
    print("File: visualization/monthly_revenue.png")

    plt.show()


if __name__ == "__main__":

    print("DataPilot AI - Monthly Revenue Analysis")

    revenue_df = get_monthly_revenue()

    print("\nMonthly Revenue:")
    print(revenue_df.to_string(index=False))

    create_monthly_chart(revenue_df)
