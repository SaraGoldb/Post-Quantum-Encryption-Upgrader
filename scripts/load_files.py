"""Delete the old fake files and load 5,000 new ones into the database."""

# lets us read settings, such as the database address
import os
# talks to PostgreSQL
import psycopg
# reads the .env file
from dotenv import load_dotenv
# our function that makes one fake file
from scripts.generate_files import make_fake_file
from app.settings import Encryption

# how many fake files to make
FILE_COUNT = 5000

# SQL to add one file
# each %(name)s gets filled in from the dictionary key with that name
# "returning id" gives back the id PostgreSQL made for the new file
INSERT_FILE = """
    insert into files (file_name, file_type, file_size, created_at, customer_count,
                       keep_until, encryption_type, key_size, encrypted_key, encapsulated_secret, upgraded_at)
    values (%(file_name)s, %(file_type)s, %(file_size)s, %(created_at)s, %(customer_count)s,
            %(keep_until)s, %(encryption_type)s, %(key_size)s, %(encrypted_key)s, %(encapsulated_secret)s, %(upgraded_at)s)
    returning id
"""

# SQL to add one risk factor to a file
# each %s gets filled in by position
INSERT_RISK = "insert into file_risk_factors (file_id, risk_factor) values (%s, %s)"

# SQL to add one past upgrade to the history
INSERT_UPGRADE = "insert into upgrades (file_id, old_key_size, upgraded_at) values (%s, %s, %s)"

# load the settings from .env
load_dotenv()

# make all the files first, before using the database
# files[0] goes with risk_lists[0], files[1] with risk_lists[1], and so on
files = []
risk_lists = []
for i in range(FILE_COUNT):
    file, risk_factors = make_fake_file()
    files.append(file)
    risk_lists.append(risk_factors)

# connect to the database; "with" saves changes and closes the connection when we're done
with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    # # TEST that the connection works: run a query and get the first row of the answer
    # row = conn.execute("SELECT COUNT(*) AS total_rows FROM file_types").fetchone()
    # print("File types in the database:", row[0])

    # delete the old fake files and start ids at 1 again, so we can rerun this safely
    conn.execute("truncate files, file_risk_factors, upgrades restart identity")

    # a cursor runs queries and holds their results
    with conn.cursor() as cur:
        # add all the files at once, and get back their new ids in order
        cur.executemany(INSERT_FILE, files, returning=True)
        file_ids = [result.fetchone()[0] for result in cur.results()]

        # make one (file_id, risk_factor) row for each risk factor of each file
        # zip pairs the first id with the first list, the second with the second, etc.
        risk_rows = []
        for file_id, risk_factors in zip(file_ids, risk_lists):
            for risk_factor in risk_factors:
                risk_rows.append((file_id, risk_factor))

        # add all the risk factors at once
        cur.executemany(INSERT_RISK, risk_rows)

        # files that already use ML-KEM were upgraded in the past, so give them a history
        upgrade_rows = []
        for file_id, file in zip(file_ids, files):
            if file["encryption_type"] == Encryption.MLKEM:
                upgrade_rows.append((file_id, file["old_key_size"], file["upgraded_at"]))
        # add all the past upgrades at once
        cur.executemany(INSERT_UPGRADE, upgrade_rows)

    # show what was added
    print("Added", len(files), "files", len(risk_rows), "risk factors, and", len(upgrade_rows), "past upgrades")