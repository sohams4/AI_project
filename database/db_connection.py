
import os

import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


# ==================================================
# ENVIRONMENT CONFIGURATION
# ==================================================

load_dotenv(override=False)


def get_config(key, default=None):
    try:
        return st.secrets.get(key, os.getenv(key, default))
    except Exception:
        return os.getenv(key, default)


DB_HOST = get_config("DB_HOST", "localhost")
DB_PORT = int(get_config("DB_PORT", "5433"))
DB_NAME = get_config("DB_NAME", "datapilot_db")
DB_USER = get_config("DB_USER", "datapilot_app")
DB_PASSWORD = get_config("DB_PASSWORD")

if not DB_PASSWORD:
    raise ValueError(
        "DB_PASSWORD is missing. Configure it in .env or Streamlit secrets."
    )


# ==================================================
# CONNECTION POOL CONFIGURATION
# ==================================================

POOL_SIZE = 5
MAX_OVERFLOW = 5
POOL_TIMEOUT = 30
POOL_RECYCLE = 240
POOL_PRE_PING = True
POOL_USE_LIFO = True

CONNECT_TIMEOUT = 10


# ==================================================
# DATABASE URL
# ==================================================

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME,
)


# ==================================================
# SQLALCHEMY ENGINE
# ==================================================

CONNECT_ARGS = {
    "connect_timeout": CONNECT_TIMEOUT,
}

if DB_HOST not in ("localhost", "127.0.0.1"):
    CONNECT_ARGS["sslmode"] = "require"


engine = create_engine(
    DATABASE_URL,
    pool_size=POOL_SIZE,
    max_overflow=MAX_OVERFLOW,
    pool_timeout=POOL_TIMEOUT,
    pool_recycle=POOL_RECYCLE,
    pool_pre_ping=POOL_PRE_PING,
    pool_use_lifo=POOL_USE_LIFO,
    connect_args=CONNECT_ARGS,
    pool_reset_on_return="rollback",
    echo=False,
)


# ==================================================
# ENGINE INITIALIZATION
# ==================================================

print("Database engine created successfully!")
print("\nSQLAlchemy Connection Pool Configuration")
print("-----------------------------------------")
print("Pool size:", POOL_SIZE)
print("Maximum overflow:", MAX_OVERFLOW)
print("Maximum connections per engine:", POOL_SIZE + MAX_OVERFLOW)
print("Pool timeout:", POOL_TIMEOUT)
print("Pool recycle:", POOL_RECYCLE)
print("Pool pre-ping:", POOL_PRE_PING)
print("Pool use LIFO:", POOL_USE_LIFO)
print("Connection timeout:", CONNECT_TIMEOUT)
