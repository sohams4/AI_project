
import pandas as pd
import matplotlib.pyplot as plt

from database.db_connection import engine


# Step 1: Retrieve country-wise sales data
query = """
SELECT
    country,
    ROUND(SUM(quantity * unitprice)::numeric, 2) AS total_revenue,
    COUNT(DISTINCT invoiceno) AS total_invoices,
    SUM(quantity) AS total_quantity
FROM public.online_retail
WHERE cancelled_invoice = FALSE
  AND invalid_price = FALSE
  AND quantity > 0
GROUP BY country
ORDER BY total_revenue DESC;
"""


# Step 2: Load data from PostgreSQL
df = pd.read_sql(query, engine)

print("\nCOUNTRY-WISE SALES ANALYSIS")
print(df.head(10).to_string(index=False))

print("\nTOTAL COUNTRIES:", len(df))
print("TOTAL REVENUE:", round(df["total_revenue"].sum(), 2))
print("TOTAL INVOICES:", df["total_invoices"].sum())


# Step 3: Select top 10 countries
top_countries = df.head(10).copy()


# Step 4: Create dashboard
fig, axes = plt.subplots(2, 2, figsize=(16, 11))

fig.suptitle(
    "DataPilot AI - Country-wise Sales Dashboard",
    fontsize=18,
    fontweight="bold"
)


# Chart 1: Revenue by country
axes[0, 0].barh(
    top_countries["country"],
    top_countries["total_revenue"],
    color="teal"
)

axes[0, 0].set_title("Top 10 Countries by Revenue")
axes[0, 0].set_xlabel("Revenue (£)")
axes[0, 0].invert_yaxis()


# Chart 2: Revenue distribution
axes[0, 1].pie(
    top_countries["total_revenue"],
    labels=top_countries["country"],
    autopct="%1.1f%%",
    startangle=90
)

axes[0, 1].set_title("Revenue Distribution")


# Chart 3: Invoice analysis
axes[1, 0].bar(
    top_countries["country"],
    top_countries["total_invoices"],
    color="orange"
)

axes[1, 0].set_title("Invoices by Country")
axes[1, 0].set_ylabel("Number of Invoices")
axes[1, 0].tick_params(axis="x", rotation=45)


# Chart 4: Quantity sold
axes[1, 1].bar(
    top_countries["country"],
    top_countries["total_quantity"],
    color="purple"
)

axes[1, 1].set_title("Quantity Sold by Country")
axes[1, 1].set_ylabel("Units Sold")
axes[1, 1].tick_params(axis="x", rotation=45)


# Step 5: Adjust layout
plt.tight_layout(rect=[0, 0, 1, 0.95])


# Step 6: Save dashboard
plt.savefig(
    "visualization/country_dashboard.png",
    dpi=300,
    bbox_inches="tight"
)

print("\nCountry-wise sales dashboard saved successfully!")
print("File: visualization/country_dashboard.png")

plt.show()
