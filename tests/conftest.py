"""Shared setup for the tests; pytest loads this file first."""

# lets us change settings
import os
# lets us make dates relative to today
from datetime import date, timedelta
# lets us point to the SQL files
from pathlib import Path
# talks to PostgreSQL
import psycopg
# runs our tests
import pytest
# makes AES keys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
# lets us call the API without starting it
from fastapi.testclient import TestClient
# gives us each row as a dictionary
from psycopg.rows import dict_row

# the throwaway database from compose.yaml, never the one in .env
TEST_DATABASE_URL = "postgresql://postgres@127.0.0.1:5433/postgres"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# these come after the test address, because api.py reads it right away
from app.api import app
from app.file_keys import lock_with_rsa
from app.settings import Encryption, AES_KEY_BITS, RSA_KEY_SIZES

# a pretend visitor to our API, shared by all the tests
@pytest.fixture(scope="session")
def client():
    # "with" starts the API properly, so it connects to the database
    with TestClient(app) as client:
        yield client

# a clean test database, for any test that asks for "database"
@pytest.fixture
def database():
    # autocommit saves each change right away, so the API can see it
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True, row_factory=dict_row) as conn:
        # throw away every table, so each test starts clean
        conn.execute("drop schema public cascade; create schema public")
        # build the tables again, then add the starting rows
        for file_name in ["schema.sql", "seed.sql"]:
            conn.execute((Path("sql") / file_name).read_text())
        # hand the connection to the test
        yield conn

# gives tests a function that adds one file and returns its id
@pytest.fixture
def add_file(database):
    # risks are risk factor names; changes replace any of the usual values
    def add(risks=(), **changes):
        # the usual values, then whatever the test wants different
        file = {
            "file_name": "test.pdf",
            "file_type": "mortgage",
            "encryption_type": Encryption.RSA,
            "key_size": 2048,
            "encrypted_key": b"not a real key",
            "customer_count": 0,
            "keep_until": date.today() + timedelta(days=365),
        } | changes
        # add the file; each %(name)s is filled in from the dictionary
        file_id = database.execute("""
            insert into files (file_name, file_type, encryption_type, key_size,
                               encrypted_key, customer_count, keep_until)
            values (%(file_name)s, %(file_type)s, %(encryption_type)s, %(key_size)s,
                    %(encrypted_key)s, %(customer_count)s, %(keep_until)s)
            returning id
        """, file).fetchone()["id"]
        # add its risk factors
        for risk in risks:
            database.execute("insert into file_risk_factors values (%s, %s)", (file_id, risk))
        return file_id
    return add

# one RSA file with a real locked key, made once for each RSA size
@pytest.fixture(params=RSA_KEY_SIZES)
def rsa_file(add_file, request):
    # the size for this run
    key_size = request.param
    # make an AES key and lock it, as the app does
    aes_key = AESGCM.generate_key(bit_length=AES_KEY_BITS)
    file_id = add_file(key_size=key_size, encrypted_key=lock_with_rsa(aes_key, key_size))
    # keep the original key, to compare after upgrading
    return file_id, aes_key, key_size