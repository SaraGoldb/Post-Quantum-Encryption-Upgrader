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
# builds the API, sends back errors such as 404, and checks values in the URL
from fastapi import FastAPI, HTTPException, Query
# our own function that moves a key from RSA to ML-KEM
from file_keys import upgrade_key
# lets us list the only values we accept
from typing import Literal
# our list of file types
from file_types import FILE_TYPES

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


# how many files to show on each page
PAGE_SIZE = 20

# run this function when someone visits /files, such as /files?page=3
@app.get("/files")
def get_files(page: int = Query(1, ge=1), 
              encryption_type: Literal["RSA", "ML-KEM"] | None = None, 
              file_type: Literal[tuple(FILE_TYPES)] | None = None):
    # read the SQL from the file
    query = Path("list_files.sql").read_text()
    # how many files come before this page
    skip = (page - 1) * PAGE_SIZE
    # connect, run the query, and return every row
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        return conn.execute(query, {"page_size": PAGE_SIZE, "skip": skip, 
                                    "encryption_type": encryption_type, 
                                    "file_type": file_type}).fetchall()


# run this function when someone asks to upgrade a file, such as /files/7/upgrade
@app.post("/files/{file_id}/upgrade")
def upgrade_file(file_id: int):
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        # find the file; %s gets filled in with file_id
        query = "select file_name, encryption_type, upgraded_at , encrypted_key, key_size from files where id = %s"
        file = conn.execute(query, (file_id,)).fetchone()

        # stop if there is no file with that id
        if file is None:
            raise HTTPException(
                status_code=404, 
                detail=f"There is no file with id {file_id}. You can find all existing files at /files."
            )

        # don't upgrade twice
        if file["encryption_type"] == "ML-KEM":
            return {"message": f"{file['file_name']} with id {file_id} was already upgraded at {file['upgraded_at']}"}

        # open the RSA lock, and lock the same key with ML-KEM
        new_key, new_secret = upgrade_key(file["encrypted_key"], file["key_size"])

        # save the new lock, and record when it happened
        update = """
            update files
            set encryption_type = 'ML-KEM', key_size = 9472, encrypted_key = %s,
                encapsulated_secret = %s, upgraded_at = now()
            where id = %s
        """
        conn.execute(update, (new_key, new_secret, file_id))

        return {"message": f"{file['file_name']} is now protected by ML-KEM"}