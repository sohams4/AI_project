
import pandas as pd
import matplotlib.pyplot as plt

from database.db_connection import engine


# Step 1: SQL query to calculate daily sales
query = """
SELECT
    DATE(invoicedate) AS sales_date,
    ROUND(
        SUM(quantity * unitprice)::numeric,
        2
    ) AS daily_revenue,
    COUNT(DISTINCT invoiceno) AS total_invoices
FROM public.online_retail
WHERE cancelled_invoice = FALSE
  AND invalid_price = FALSE
  AND quantity > 0
GROUP BY DATE(invoicedate)
ORDER BY sales_date;
"""


# Step 2: Retrieve data from PostgreSQL
df = pd.read_sql(query, engine)

print("\nDAILY SALES TREND")
print(df.head(10).to_string(index=False))

print("\nTOTAL DAYS:", len(df))
print("TOTAL REVENUE:", round(df["daily_revenue"].sum(), 2))


# Step 3: Create daily revenue chart
plt.figure(figsize=(14, 6))

plt.plot(
    df["sales_date"],
    df["daily_revenue"],
    color="teal",
    linewidth=1.5
)

plt.xlabel("Date")
plt.ylabel("Daily Revenue (£)")
plt.title("Daily Sales Revenue Trend")

plt.xticks(rotation=45)
plt.grid(axis="y", linestyle="--", alpha=0.5)

plt.tight_layout()

# Step 4: Save revenue chart
plt.savefig(
    "visualization/sales_trends.png",
    dpi=300,
    bbox_inches="tight"
)

print("\nDaily sales trend chart saved successfully!")
print("File: visualization/sales_trends.png")

plt.show()


# Step 5: Create daily invoice volume chart
plt.figure(figsize=(14, 6))

plt.plot(
    df["sales_date"],
    df["total_invoices"],
    color="darkorange",
    linewidth=1.5
)

plt.xlabel("Date")
plt.ylabel("Number of Invoices")
plt.title("Daily Invoice Volume Trend")

plt.xticks(rotation=45)
plt.grid(axis="y", linestyle="--", alpha=0.5)

plt.tight_layout()

# Step 6: Save invoice volume chart
plt.savefig(
    "visualization/daily_invoice_volume.png",
    dpi=300,
    bbox_inches="tight"
)

print("\nDaily invoice volume chart saved successfully!")
print("File: visualization/daily_invoice_volume.png")

plt.show()
