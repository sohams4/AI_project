
import pandas as pd
import matplotlib.pyplot as plt

from sqlalchemy import text
from database.db_connection import engine


def get_top_customers():

    query = text("""
        SELECT
            customerid,
            SUM(quantity * unitprice) AS revenue
        FROM public.online_retail
        WHERE customerid IS NOT NULL
          AND cancelled_invoice = FALSE
          AND invalid_price = FALSE
          AND quantity > 0
        GROUP BY customerid
        ORDER BY revenue DESC
        LIMIT 10
    """)

    df = pd.read_sql(query, engine)

    return df


def create_customer_chart(df):

    plt.figure(figsize=(12, 7))

    df["customerid"] = df["customerid"].astype(str)

    plt.barh(
        df["customerid"],
        df["revenue"],
        color="teal"
    )

    plt.title(
        "Top 10 Customers by Revenue",
        fontsize=16,
        fontweight="bold"
    )

    plt.xlabel("Revenue (£)")
    plt.ylabel("Customer ID")

    plt.gca().invert_yaxis()

    plt.grid(axis="x", linestyle="--", alpha=0.4)

    plt.tight_layout()

    plt.savefig(
        "visualization/top_customers.png",
        dpi=300
    )

    print("Customer revenue chart saved successfully!")
    print("File: visualization/top_customers.png")

    plt.show()


if __name__ == "__main__":

    print("DataPilot AI - Customer Revenue Analysis")

    customer_df = get_top_customers()

    print("\nTop 10 Customers:")
    print(customer_df.to_string(index=False))

    create_customer_chart(customer_df)
