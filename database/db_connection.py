
import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

try:
    DATABASE_URL = st.secrets["DATABASE_URL"]

except Exception:
    raise ValueError(
        "DATABASE_URL is missing. Configure it in Streamlit Secrets."
    )


# ==================================================
# DATABASE DRIVER
# ==================================================

# Use the installed psycopg2 driver
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://",
        "postgresql+psycopg2://",
        1
    )


# ==================================================
# CONNECTION POOL
# ==================================================

engine = create_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=5,
    pool_timeout=30,
    pool_recycle=240,
    pool_pre_ping=True,
    connect_args={
        "connect_timeout": 10,
        "sslmode": "require"
    },
    echo=False
)

print("DataPilot AI database engine created successfully!")
