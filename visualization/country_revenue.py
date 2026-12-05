
import pandas as pd
import matplotlib.pyplot as plt

from sqlalchemy import text
from database.db_connection import engine


def get_country_revenue():

    query = text("""
        SELECT
            country,
            SUM(quantity * unitprice) AS revenue
        FROM public.online_retail
        WHERE cancelled_invoice = FALSE
          AND invalid_price = FALSE
          AND quantity > 0
        GROUP BY country
        ORDER BY revenue DESC
        LIMIT 10
    """)

    df = pd.read_sql(query, engine)

    return df


def create_revenue_chart(df):

    plt.figure(figsize=(12, 7))

    plt.barh(
        df["country"],
        df["revenue"],
        color="steelblue"
    )

    plt.title(
        "Top 10 Countries by Revenue",
        fontsize=16,
        fontweight="bold"
    )

    plt.xlabel("Revenue (£)", fontsize=12)
    plt.ylabel("Country", fontsize=12)

    plt.gca().invert_yaxis()

    plt.grid(axis="x", linestyle="--", alpha=0.4)

    plt.tight_layout()

    plt.savefig(
        "visualization/country_revenue.png",
        dpi=300
    )

    print("Chart saved successfully!")
    print("File: visualization/country_revenue.png")

    plt.show()


if __name__ == "__main__":

    print("DataPilot AI - Country Revenue Analysis")

    revenue_df = get_country_revenue()

    print("\nTop 10 Countries:")
    print(revenue_df.to_string(index=False))

    create_revenue_chart(revenue_df)
