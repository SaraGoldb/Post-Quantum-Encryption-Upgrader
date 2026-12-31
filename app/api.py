"""The API: lists, ranks and upgrades files, and tracks progress."""

# lets us read settings, such as the database address
import os
# lets us open files, such as progress.sql
from pathlib import Path
# gives us each row as a dictionary, so it has column names
from psycopg.rows import dict_row
# keeps database connections open, so we can reuse them
from psycopg_pool import ConnectionPool
# lets us run code when the API starts and stops
from contextlib import asynccontextmanager
# reads the .env file
from dotenv import load_dotenv
# builds the API, sends back errors such as 404, and checks values in the URL
from fastapi import FastAPI, HTTPException, Query
# lets us list the only values we accept
from typing import Annotated, Literal
# our own function that moves a key from RSA to ML-KEM
from app.file_keys import upgrade_key
# our list of file types
from app.file_types import FILE_TYPES
# global variables
from app.settings import Encryption, PAGE_SIZE, MLKEM_KEY_SIZE, RISKIEST_COUNT

# load the settings from .env
load_dotenv()

# up to 5 shared connections; "check" replaces any that stopped working
pool = ConnectionPool(
    os.environ["DATABASE_URL"], min_size=1, max_size=5, open=False,
    check=ConnectionPool.check_connection, kwargs={"row_factory": dict_row},
)

# open the pool when the API starts, and close it when the API stops
@asynccontextmanager
async def lifespan(app):
    pool.open()
    yield
    pool.close()

# create the API
app = FastAPI(lifespan=lifespan)

# the biggest page number we accept
MAX_PAGE = 1_000_000
# a page number from the URL, used by all three lists
Page = Annotated[int, Query(ge=1, le=MAX_PAGE)]

# runs one of our SQL files and returns every row
def run_query(file_name, params=None):
    # read the SQL from the file
    query = (Path("sql") / file_name).read_text()
    # borrow a connection, run the query, and return every row
    with pool.connection() as conn:
        return conn.execute(query, params).fetchall()

# runs a query for one page of rows; filters are any extra values the SQL needs
def run_query_paginated(file_name, page, **filters):
    # how many rows come before this page
    skip = (page - 1) * PAGE_SIZE
    return run_query(file_name, {"page_size": PAGE_SIZE, "skip": skip, **filters})

# stops with a 404 if there's no file with that id
def check_file_found(file, file_id):
    # None and an empty list both count as not found
    if not file:
        raise HTTPException(
            status_code=404,
            detail=f"There is no file with ID {file_id}. You can find all existing files in All Files.",
        )

# run this function when someone visits /progress
@app.get("/progress")
def get_progress():
    return run_query("progress.sql")

# run this function when someone visits /riskiest-files
@app.get("/riskiest-files")
def get_riskiest_files(page: Page = 1):
    return run_query_paginated("rank_files.sql", page, riskiest_count=RISKIEST_COUNT)

# run this function when someone visits /files, such as /files?page=3
@app.get("/files")
def get_files(page: Page = 1, encryption_type: Encryption | None = None, 
              file_type: Literal[tuple(FILE_TYPES)] | None = None):
    return run_query_paginated("list_files.sql", page, encryption_type=encryption_type, 
                          file_type=file_type)

# run this function when someone asks for one file, such as /files/7
@app.get("/files/{file_id}")
def get_file(file_id: int):
    files = run_query("get_file.sql", {"file_id": file_id})

    # explain why it won't work if there is no file with that id
    check_file_found(files, file_id)

    return files[0]

# run this function when someone asks to upgrade a file, such as /files/7/upgrade
@app.post("/files/{file_id}/upgrade")
def upgrade_file(file_id: int):
    with pool.connection() as conn:
        # find the file; %s gets filled in with file_id
        query = "select file_name, encryption_type, upgraded_at , encrypted_key, key_size from files where id = %s for update"
        file = conn.execute(query, (file_id,)).fetchone()

        # stop if there is no file with that id
        check_file_found(file, file_id)

        # don't upgrade twice
        if file["encryption_type"] == Encryption.MLKEM:
            # send the time by itself, so the web page can show it in the right time zone
            return {"message": "This file was already upgraded",
                    "upgraded_at": file["upgraded_at"]}
        
        # open the RSA lock, and lock the same key with ML-KEM
        new_key, new_secret = upgrade_key(file["encrypted_key"], file["key_size"])

        # save the new lock, and record when it happened
        update = """
            update files
            set encryption_type = 'ML-KEM', key_size = %s, encrypted_key = %s,
                encapsulated_secret = %s, upgraded_at = now()
            where id = %s
        """
        conn.execute(update, (MLKEM_KEY_SIZE, new_key, new_secret, file_id))

        # add this upgrade to the history
        history = "insert into upgrades (file_id, old_key_size) values (%s, %s)"
        conn.execute(history, (file_id, file["key_size"]))

        return {"message": f"{file['file_name']} is now protected by ML-KEM", 
                "old_key_size": file["key_size"]}

# run this function when someone visits /audit, such as /audit?page=2
@app.get("/audit")
def get_audit(page: Page = 1):
    return run_query_paginated("audit.sql", page)
