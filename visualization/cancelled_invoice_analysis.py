
import pandas as pd
import matplotlib.pyplot as plt

from database.db_connection import engine


# Step 1: Retrieve cancelled invoice summary
summary_query = """
SELECT
    COUNT(*) AS cancelled_transactions,
    COUNT(DISTINCT invoiceno) AS cancelled_invoices,
    SUM(ABS(quantity)) AS cancelled_quantity,
    ROUND(
        SUM(ABS(quantity * unitprice))::numeric,
        2
    ) AS cancelled_value
FROM public.online_retail
WHERE cancelled_invoice = TRUE;
"""


# Step 2: Retrieve monthly cancelled invoice trends
monthly_query = """
SELECT
    DATE_TRUNC('month', invoicedate) AS month,
    COUNT(DISTINCT invoiceno) AS cancelled_invoices,
    ROUND(
        SUM(ABS(quantity * unitprice))::numeric,
        2
    ) AS cancelled_value
FROM public.online_retail
WHERE cancelled_invoice = TRUE
GROUP BY DATE_TRUNC('month', invoicedate)
ORDER BY month;
"""


# Step 3: Retrieve cancelled transactions by country
country_query = """
SELECT
    country,
    COUNT(DISTINCT invoiceno) AS cancelled_invoices,
    ROUND(
        SUM(ABS(quantity * unitprice))::numeric,
        2
    ) AS cancelled_value
FROM public.online_retail
WHERE cancelled_invoice = TRUE
GROUP BY country
ORDER BY cancelled_value DESC
LIMIT 10;
"""


# Step 4: Load PostgreSQL data into pandas
summary_df = pd.read_sql(summary_query, engine)
monthly_df = pd.read_sql(monthly_query, engine)
country_df = pd.read_sql(country_query, engine)


# Step 5: Display summary
print("\nCANCELLED INVOICE ANALYSIS")

print("\nCANCELLED TRANSACTION SUMMARY")
print(summary_df.to_string(index=False))

print("\nMONTHLY CANCELLED INVOICES")
print(monthly_df.head(10).to_string(index=False))

print("\nTOP 10 COUNTRIES BY CANCELLED VALUE")
print(country_df.to_string(index=False))


# Step 6: Create dashboard
fig, axes = plt.subplots(2, 2, figsize=(16, 11))

fig.suptitle(
    "DataPilot AI - Cancelled Invoice Analysis",
    fontsize=18,
    fontweight="bold"
)


# Chart 1: Cancelled invoices by month
axes[0, 0].plot(
    monthly_df["month"],
    monthly_df["cancelled_invoices"],
    color="red",
    marker="o"
)

axes[0, 0].set_title("Monthly Cancelled Invoices")
axes[0, 0].set_xlabel("Month")
axes[0, 0].set_ylabel("Cancelled Invoices")
axes[0, 0].tick_params(axis="x", rotation=45)
axes[0, 0].grid(alpha=0.3)


# Chart 2: Monthly cancelled value
axes[0, 1].plot(
    monthly_df["month"],
    monthly_df["cancelled_value"],
    color="darkorange",
    marker="o"
)

axes[0, 1].set_title("Monthly Cancelled Transaction Value")
axes[0, 1].set_xlabel("Month")
axes[0, 1].set_ylabel("Value (£)")
axes[0, 1].tick_params(axis="x", rotation=45)
axes[0, 1].grid(alpha=0.3)


# Chart 3: Top countries by cancelled value
axes[1, 0].barh(
    country_df["country"],
    country_df["cancelled_value"],
    color="crimson"
)

axes[1, 0].set_title("Top 10 Countries by Cancelled Value")
axes[1, 0].set_xlabel("Cancelled Value (£)")
axes[1, 0].invert_yaxis()


# Chart 4: Cancelled invoice count by country
axes[1, 1].bar(
    country_df["country"],
    country_df["cancelled_invoices"],
    color="purple"
)

axes[1, 1].set_title("Cancelled Invoices by Country")
axes[1, 1].set_ylabel("Number of Invoices")
axes[1, 1].tick_params(axis="x", rotation=45)


# Step 7: Adjust layout
plt.tight_layout(rect=[0, 0, 1, 0.95])


# Step 8: Save dashboard
plt.savefig(
    "visualization/cancelled_invoice_analysis.png",
    dpi=300,
    bbox_inches="tight"
)

print("\nCancelled invoice dashboard saved successfully!")
print("File: visualization/cancelled_invoice_analysis.png")

plt.show()
