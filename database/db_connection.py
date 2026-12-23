
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


# ==================================================
# ENVIRONMENT CONFIGURATION
# ==================================================

load_dotenv(override=False)


DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5433"))
DB_NAME = os.getenv("DB_NAME", "datapilot_db")
DB_USER = os.getenv("DB_USER", "datapilot_app")
DB_PASSWORD = os.getenv("DB_PASSWORD")


if not DB_PASSWORD:
    raise ValueError(
        "DB_PASSWORD is missing. Check your project's .env file."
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


# ==================================================
# DATABASE CONNECTION CONFIGURATION
# ==================================================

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

engine = create_engine(
    DATABASE_URL,

    # Connection pool settings
    pool_size=POOL_SIZE,
    max_overflow=MAX_OVERFLOW,
    pool_timeout=POOL_TIMEOUT,
    pool_recycle=POOL_RECYCLE,

    # Stale connection detection
    pool_pre_ping=POOL_PRE_PING,

    # Prefer recently used connections
    pool_use_lifo=POOL_USE_LIFO,

    # Connection establishment settings
    connect_args={
        "connect_timeout": CONNECT_TIMEOUT,
    },

    # Reset transaction state when returning connections
    pool_reset_on_return="rollback",

    # Disable SQL statement logging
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
