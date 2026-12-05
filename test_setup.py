import pandas as pd
import sqlalchemy
import psycopg2
import dotenv
import pytest

print("DataPilot AI - Environment Test")
print("--------------------------------")

print("Pandas version:", pd.__version__)
print("SQLAlchemy version:", sqlalchemy.__version__)
print("Psycopg2 version:", psycopg2.__version__)
print("Python-dotenv imported successfully")
print("Pytest imported successfully")

print("--------------------------------")
print("All libraries imported successfully!")