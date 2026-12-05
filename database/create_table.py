from sqlalchemy import text
from database.db_connection import engine

create_table_query = """
CREATE TABLE online_retail (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    InvoiceNo VARCHAR(20),
    StockCode VARCHAR(20),
    Description TEXT,
    Quantity INTEGER,
    InvoiceDate TIMESTAMP,
    UnitPrice NUMERIC(12, 2),
    CustomerID INTEGER,
    Country VARCHAR(100),
    missing_description BOOLEAN,
    missing_customer_id BOOLEAN,
    negative_quantity BOOLEAN,
    invalid_price BOOLEAN,
    cancelled_invoice BOOLEAN
);
"""

with engine.connect() as connection:
    connection.execute(text(create_table_query))
    connection.commit()

print("online_retail table created successfully!")