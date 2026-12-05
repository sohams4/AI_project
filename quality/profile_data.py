import pandas as pd

# Read the original dataset
file_path = "data/raw/Online Retail.xlsx"
df = pd.read_excel(file_path)

# 1. Dataset information
print("\nDATASET INFORMATION:")
print(df.info())

# 2. Missing values
print("\nMISSING VALUES:")
print(df.isnull().sum())

# 3. Duplicate records
print("\nDUPLICATE RECORDS:")
print(df.duplicated().sum())

# 4. Negative quantities
print("\nNEGATIVE QUANTITIES:")
print((df["Quantity"] < 0).sum())

# 5. Invalid prices
print("\nZERO OR NEGATIVE PRICES:")
print((df["UnitPrice"] <= 0).sum())

# 6. Statistical summary
print("\nSTATISTICAL SUMMARY:")
print(df.describe())
