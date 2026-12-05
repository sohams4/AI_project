
import pandas as pd
from sqlalchemy import text
from database.db_connection import engine

# Dataset configuration
CSV_FILE = "data/processed/online_retail_cleaned.csv"

# Number of records inserted per batch
BATCH_SIZE = 5000

# Expected number of records
EXPECTED_ROWS = 536641

print("DataPilot AI - CSV to PostgreSQL Importer")
print("------------------------------------------")

def read_csv_file():
    """Read and validate the cleaned CSV dataset."""

    print("\nSTEP 1: Reading cleaned CSV...")

    df = pd.read_csv(
        CSV_FILE,
        dtype={
            "InvoiceNo": "string",
            "StockCode": "string",
            "Description": "string",
            "Country": "string"
        }
    )

    print("CSV loaded successfully!")
    print("Total rows:", len(df))
    print("Total columns:", len(df.columns))

    # Verify the expected number of records
    if len(df) != EXPECTED_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS} rows, "
            f"but found {len(df)} rows."
        )

    print("Dataset row count verified!")

    return df

def check_database():
    """Verify that the destination table is safe for importing."""

    print("\nSTEP 2: Checking PostgreSQL table...")

    with engine.connect() as connection:

        # Check existing record count
        existing_rows = connection.execute(
            text("SELECT COUNT(*) FROM public.online_retail")
        ).scalar_one()

        print("Existing database records:", existing_rows)

        # Prevent accidental duplicate imports
        if existing_rows != 0:
            raise RuntimeError(
                "Import stopped! The destination table is not empty. "
                "No records were inserted."
            )

        # Verify destination columns
        database_columns = connection.execute(
            text("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                AND table_name = 'online_retail'
                ORDER BY ordinal_position
            """)
        ).scalars().all()

        print("Database columns:", len(database_columns))

        if len(database_columns) != 14:
            raise RuntimeError(
                "Unexpected database structure. Import stopped."
            )

    print("Database safety check passed!")

def insert_data(df):
    """Insert CSV records into PostgreSQL in batches."""

    print("\nSTEP 3: Preparing database insertion...")

    # Map CSV columns to PostgreSQL column names
    column_mapping = {
        "InvoiceNo": "invoiceno",
        "StockCode": "stockcode",
        "Description": "description",
        "Quantity": "quantity",
        "InvoiceDate": "invoicedate",
        "UnitPrice": "unitprice",
        "CustomerID": "customerid",
        "Country": "country",
        "missing_description": "missing_description",
        "missing_customer_id": "missing_customer_id",
        "negative_quantity": "negative_quantity",
        "invalid_price": "invalid_price",
        "cancelled_invoice": "cancelled_invoice"
    }

    # Convert CSV column names to database column names
    df = df.rename(columns=column_mapping)

    # Convert dates into datetime values
    
    df["invoicedate"] = pd.to_datetime(
        df["invoicedate"],
        errors="raise"
    )

    # Convert CustomerID into nullable integers
    df["customerid"] = pd.to_numeric(
        df["customerid"],
        errors="raise"
    ).map(
        lambda value: int(value) if pd.notna(value) else None
    )

    # Convert missing values into Python None
    df = df.astype(object).where(pd.notna(df), None)

    print("Data conversion completed.")
    print("Records ready:", len(df))

    return df

def load_into_database(df):
    """Insert all records into PostgreSQL using safe batches."""

    print("\nSTEP 4: Starting PostgreSQL batch insertion...")

    # Verify the dataset size before insertion
    if len(df) != EXPECTED_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS} records, got {len(df)}."
        )

    # SQL INSERT statement: deliberately excludes the id column
    insert_statement = text("""
        INSERT INTO public.online_retail (
            invoiceno,
            stockcode,
            description,
            quantity,
            invoicedate,
            unitprice,
            customerid,
            country,
            missing_description,
            missing_customer_id,
            negative_quantity,
            invalid_price,
            cancelled_invoice
        )
        VALUES (
            :invoiceno,
            :stockcode,
            :description,
            :quantity,
            :invoicedate,
            :unitprice,
            :customerid,
            :country,
            :missing_description,
            :missing_customer_id,
            :negative_quantity,
            :invalid_price,
            :cancelled_invoice
        )
    """)

    inserted_rows = 0

    
    # One transaction for the complete import
    with engine.begin() as connection:

        # Prevent concurrent modifications during import
        connection.execute(
            text(
                "LOCK TABLE public.online_retail "
                "IN EXCLUSIVE MODE"
            )
        )

        # Check that the table is empty
        existing_rows = connection.execute(
            text("SELECT COUNT(*) FROM public.online_retail")
        ).scalar_one()

        if existing_rows != 0:
            raise RuntimeError(
                "Import stopped! The destination table is not empty."
            )

        # Insert records in batches
        for start in range(0, len(df), BATCH_SIZE):

            batch = df.iloc[
                start:start + BATCH_SIZE
            ].to_dict(orient="records")

            connection.execute(insert_statement, batch)

            inserted_rows += len(batch)

            print(
                f"Inserted {inserted_rows:,} "
                f"/ {EXPECTED_ROWS:,} records"
            )

        # Verify the count before committing
        final_count = connection.execute(
            text("SELECT COUNT(*) FROM public.online_retail")
        ).scalar_one()

        if final_count != EXPECTED_ROWS:
            raise RuntimeError(
                f"Import verification failed. "
                f"Expected {EXPECTED_ROWS}, found {final_count}."
            )

    # Transaction committed successfully
    print("\nImport transaction committed successfully!")
    print("Final database records:", final_count)

if __name__ == "__main__":

    try:
        # Step 1: Read the cleaned CSV
        df = read_csv_file()

        # Step 2: Check database safety
        check_database()

        # Step 3: Convert data types
        df = insert_data(df)

        # Step 4: Insert records into PostgreSQL
        load_into_database(df)

        print("\nDataPilot AI import completed successfully!")

    except Exception as error:
        print("\nIMPORT FAILED!")
        print("Reason:", error)
        raise
