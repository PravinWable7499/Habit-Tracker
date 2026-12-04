# import pyodbc

# def get_connection():
#     conn = pyodbc.connect(
#         "DRIVER={ODBC Driver 18 for SQL Server};"
#         "SERVER=LAPTOP-4B5G2VO0;"
#         "DATABASE=HabitTrackerDB;"
#         "Trusted_Connection=yes;"
#         "TrustServerCertificate=yes;"
#     )
#     return conn


# import os
# import pyodbc


# def get_connection():
#     driver = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
#     server = os.getenv("DB_SERVER", "localhost\\SQLEXPRESS")  # update to your new laptop's instance
#     database = os.getenv("DB_NAME", "HabitTrackerDB")

#     conn_str = (
#         f"DRIVER={{{driver}}};"
#         f"SERVER={server};"
#         f"DATABASE={database};"
#         "Trusted_Connection=yes;"
#         "TrustServerCertificate=yes;"
#     )
#     return pyodbc.connect(conn_str)


import os
import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL environment variable is not set")
    return psycopg.connect(database_url)