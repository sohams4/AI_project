
import pandas as pd
import matplotlib.pyplot as plt

from database.db_connection import engine


# Step 1: SQL query to retrieve top 10 products
query = """
SELECT
    stockcode,
    COALESCE(
        NULLIF(TRIM(description), ''),
        'Unknown Product'
    ) AS description,
    ROUND(
        SUM(quantity * unitprice)::numeric,
        2
    ) AS revenue
FROM public.online_retail
WHERE cancelled_invoice = FALSE
  AND invalid_price = FALSE
  AND quantity > 0
GROUP BY
    stockcode,
    COALESCE(
        NULLIF(TRIM(description), ''),
        'Unknown Product'
    )
ORDER BY revenue DESC
LIMIT 10;
"""


# Step 2: Retrieve data from PostgreSQL
df = pd.read_sql(query, engine)

print("\nTOP 10 PRODUCTS BY REVENUE")
print(df.to_string(index=False))


# Step 3: Create product labels
df["product_label"] = (
    df["stockcode"].astype(str)
    + " - "
    + df["description"].astype(str)
)

# Step 4: Create horizontal bar chart
plt.figure(figsize=(12, 7))

plt.barh(
    df["product_label"],
    df["revenue"],
    color="teal"
)

plt.xlabel("Revenue (£)")
plt.ylabel("Product")
plt.title("Top 10 Products by Revenue")

# Display highest revenue product at the top
plt.gca().invert_yaxis()

plt.tight_layout()


# Step 5: Save chart
plt.savefig(
    "visualization/top_products.png",
    dpi=300,
    bbox_inches="tight"
)

print("\nProduct revenue chart saved successfully!")
print("File: visualization/top_products.png")

plt.show()
