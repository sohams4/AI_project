import pandas as pd

# Define the dataset location
file_path = "data/raw/Online Retail.xlsx"

# Read the Excel file
df = pd.read_excel(file_path)

# Display the first five records
print("\nFIRST FIVE RECORDS:")
print(df.head())

# Display dataset dimensions
print("\nDATASET SHAPE:")
print(df.shape)

# Display column names
print("\nCOLUMN NAMES:")
print(df.columns.tolist())

# Display column data types
print("\nDATA TYPES:")
print(df.dtypes)