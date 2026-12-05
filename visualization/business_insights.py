
import pandas as pd
import matplotlib.pyplot as plt

from database.db_connection import engine


# Step 1: Retrieve overall business KPIs
kpi_query = """
SELECT
    ROUND(SUM(quantity * unitprice)::numeric, 2) AS total_revenue,
    COUNT(DISTINCT invoiceno) AS total_invoices,
    COUNT(DISTINCT customerid) AS total_customers,
    ROUND(AVG(quantity * unitprice)::numeric, 2) AS avg_transaction_value,
    SUM(quantity) AS total_quantity
FROM public.online_retail
WHERE cancelled_invoice = FALSE
  AND invalid_price = FALSE
  AND quantity > 0;
"""


# Step 2: Retrieve monthly revenue
monthly_query = """
SELECT
    DATE_TRUNC('month', invoicedate) AS month,
    ROUND(SUM(quantity * unitprice)::numeric, 2) AS revenue
FROM public.online_retail
WHERE cancelled_invoice = FALSE
  AND invalid_price = FALSE
  AND quantity > 0
GROUP BY DATE_TRUNC('month', invoicedate)
ORDER BY month;
"""


# Step 3: Retrieve top countries
country_query = """
SELECT
    country,
    ROUND(SUM(quantity * unitprice)::numeric, 2) AS revenue
FROM public.online_retail
WHERE cancelled_invoice = FALSE
  AND invalid_price = FALSE
  AND quantity > 0
GROUP BY country
ORDER BY revenue DESC
LIMIT 10;
"""


# Step 4: Retrieve average revenue per customer
customer_query = """
SELECT
    customerid,
    SUM(quantity * unitprice) AS customer_revenue
FROM public.online_retail
WHERE cancelled_invoice = FALSE
  AND invalid_price = FALSE
  AND quantity > 0
  AND customerid IS NOT NULL
GROUP BY customerid;
"""


# Step 5: Load data from PostgreSQL
kpi_df = pd.read_sql(kpi_query, engine)
monthly_df = pd.read_sql(monthly_query, engine)
country_df = pd.read_sql(country_query, engine)
customer_df = pd.read_sql(customer_query, engine)


# Step 6: Calculate business KPIs
total_revenue = float(kpi_df["total_revenue"].iloc[0])
total_invoices = int(kpi_df["total_invoices"].iloc[0])
total_customers = int(kpi_df["total_customers"].iloc[0])
avg_transaction = float(kpi_df["avg_transaction_value"].iloc[0])
total_quantity = int(kpi_df["total_quantity"].iloc[0])

avg_customer_revenue = customer_df["customer_revenue"].mean()


# Step 7: Calculate monthly growth percentage
monthly_df["growth_percentage"] = (
    monthly_df["revenue"].pct_change() * 100
)


# Step 8: Print business report
print("\nDATAPILOT AI - BUSINESS INSIGHTS")

print("\nKEY PERFORMANCE INDICATORS")
print("Total Revenue: £", round(total_revenue, 2))
print("Total Invoices:", total_invoices)
print("Total Customers:", total_customers)
print("Average Transaction Value: £", round(avg_transaction, 2))
print("Average Revenue Per Customer: £", round(avg_customer_revenue, 2))
print("Total Quantity Sold:", total_quantity)

print("\nMONTHLY REVENUE GROWTH")
print(monthly_df.tail(10).to_string(index=False))


# Step 9: Create dashboard
fig, axes = plt.subplots(2, 2, figsize=(16, 11))

fig.suptitle(
    "DataPilot AI - Business Insights Dashboard",
    fontsize=19,
    fontweight="bold"
)


# Chart 1: Monthly revenue
axes[0, 0].plot(
    monthly_df["month"],
    monthly_df["revenue"],
    marker="o",
    color="teal"
)

axes[0, 0].set_title("Monthly Revenue Trend")
axes[0, 0].set_ylabel("Revenue (£)")
axes[0, 0].tick_params(axis="x", rotation=45)
axes[0, 0].grid(alpha=0.3)


# Chart 2: Monthly growth percentage
axes[0, 1].bar(
    monthly_df["month"].astype(str),
    monthly_df["growth_percentage"],
    color="orange"
)

axes[0, 1].set_title("Monthly Revenue Growth (%)")
axes[0, 1].set_ylabel("Growth (%)")
axes[0, 1].tick_params(axis="x", rotation=45)


# Chart 3: Top 10 countries
axes[1, 0].barh(
    country_df["country"],
    country_df["revenue"],
    color="royalblue"
)

axes[1, 0].set_title("Top 10 Countries by Revenue")
axes[1, 0].set_xlabel("Revenue (£)")
axes[1, 0].invert_yaxis()


# Chart 4: Customer revenue distribution
axes[1, 1].hist(
    customer_df["customer_revenue"],
    bins=20,
    color="purple",
    edgecolor="black"
)

axes[1, 1].set_title("Customer Revenue Distribution")
axes[1, 1].set_xlabel("Customer Revenue (£)")
axes[1, 1].set_ylabel("Number of Customers")


# Step 10: Adjust layout
plt.tight_layout(rect=[0, 0, 1, 0.95])


# Step 11: Save dashboard
plt.savefig(
    "visualization/business_insights.png",
    dpi=300,
    bbox_inches="tight"
)

print("\nBusiness insights dashboard saved successfully!")
print("File: visualization/business_insights.png")

plt.show()
