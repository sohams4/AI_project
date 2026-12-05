import pandas as pd

# 1. Read the original dataset
file_path = "data/raw/Online Retail.xlsx"

df = pd.read_excel(file_path)

print("Original records:", len(df))


# 2. Remove exact duplicate records
df = df.drop_duplicates()

print("Records after removing duplicates:", len(df))


# 3. Create data quality flags

df["missing_description"] = df["Description"].isnull()

df["missing_customer_id"] = df["CustomerID"].isnull()

df["negative_quantity"] = df["Quantity"] < 0

df["invalid_price"] = df["UnitPrice"] <= 0

df["cancelled_invoice"] = (
    df["InvoiceNo"].astype(str).str.startswith("C")
)


# 4. Display quality summary

print("\nDATA QUALITY SUMMARY")

print("Missing descriptions:",
      df["missing_description"].sum())

print("Missing customer IDs:",
      df["missing_customer_id"].sum())

print("Negative quantities:",
      df["negative_quantity"].sum())

print("Invalid prices:",
      df["invalid_price"].sum())

print("Cancellation invoices:",
      df["cancelled_invoice"].sum())


# 5. Save processed dataset

output_path = "data/processed/online_retail_cleaned.csv"

df.to_csv(output_path, index=False)

print("\nProcessed dataset saved successfully!")

print("Output location:", output_path)

print("Final records:", len(df))