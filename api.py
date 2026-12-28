"""The API: ranks files by risk and tracks upgrade progress."""

# lets us read settings, such as the database address
import os
# lets us open files, such as progress.sql
from pathlib import Path
# talks to PostgreSQL
import psycopg
# gives us each row as a dictionary, so it has column names
from psycopg.rows import dict_row
# reads the .env file
from dotenv import load_dotenv
# builds the API
from fastapi import FastAPI

# load the settings from .env
load_dotenv()

# create the API
app = FastAPI()

# run this function when someone visits /progress
@app.get("/progress")
def get_progress():
    # read the SQL from the file
    query = Path("progress.sql").read_text()
    # connect, run the query, and return every row
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        return conn.execute(query).fetchall()

# run this function when someone visits /riskiest-files
@app.get("/riskiest-files")
def get_riskiest_files(limit: int = 10):
    # read the SQL from the file
    query = Path("rank_files.sql").read_text()
    # connect, run the query, and return every row
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        return conn.execute(query, {"limit": limit}).fetchall()