import os

import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url


# ==================================================
# ENVIRONMENT CONFIGURATION
# ==================================================

load_dotenv(override=False)


def get_config(key, default=None):
    try:
        return st.secrets.get(key, os.getenv(key, default))
    except Exception:
        return os.getenv(key, default)


# ==================================================
# NEON DATABASE CONNECTION
# ==================================================

DATABASE_URL = get_config("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError(
        "DATABASE_URL is missing. Configure it in Streamlit secrets."
    )

# Parse the connection string safely
database_url = make_url(DATABASE_URL)

# Ensure SSL for Neon PostgreSQL
if database_url.host and database_url.host != "localhost":
    database_url = database_url.update_query_dict(
        {"sslmode": "require"}
    )

# ==================================================
# CONNECTION POOL CONFIGURATION
# ==================================================

POOL_SIZE = 5
MAX_OVERFLOW = 5
POOL_TIMEOUT = 30
POOL_RECYCLE = 240
POOL_PRE_PING = True

CONNECT_ARGS = {
    "connect_timeout": 10,
}

# ==================================================
# SQLALCHEMY ENGINE
# ==================================================

database_url = database_url.replace(
    "postgresql://",
    "postgresql+psycopg2://",
    1
)

engine = create_engine(
    database_url,
    pool_size=POOL_SIZE,
    max_overflow=MAX_OVERFLOW,
    pool_timeout=POOL_TIMEOUT,
    pool_recycle=POOL_RECYCLE,
    pool_pre_ping=POOL_PRE_PING,
    connect_args=CONNECT_ARGS,
    pool_reset_on_return="rollback",
    echo=False,
)

print("Database engine created successfully!")
def test_database_connection():
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")

        return True, "PostgreSQL connected successfully!"

    except Exception as e:
        logger_error = str(e)
        return False, logger_error
