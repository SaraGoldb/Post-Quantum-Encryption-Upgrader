"""Check upgrading files, using the test database."""

# opens an ML-KEM lock
from app.file_keys import open_with_mlkem

# a clean database has no files yet
def test_starts_empty(database):
    row = database.execute("select count(*) as total from files").fetchone()
    assert row["total"] == 0

# upgrading changes the lock, keeps the same key, and records it once
def test_upgrade_once(client, database, rsa_file):
    file_id, aes_key, key_size = rsa_file
    # upgrade through the API, like the Upgrade button does
    answer = client.post(f"/files/{file_id}/upgrade")
    assert answer.status_code == 200
    # the page needs the old size to show the upgrade steps
    assert answer.json()["old_key_size"] == key_size
    # read the file back from the database
    file = database.execute("select * from files where id = %s", (file_id,)).fetchone()
    assert file["encryption_type"] == "ML-KEM"
    # the new lock opens the same key
    assert open_with_mlkem(file["encrypted_key"], file["encapsulated_secret"]) == aes_key
    # one row of history
    history = database.execute("select * from upgrades").fetchall()
    assert len(history) == 1
    # the history row is for this file, and remembers its old RSA size
    assert history[0]["file_id"] == file_id
    assert history[0]["old_key_size"] == key_size

# upgrading a second time changes nothing
def test_upgrade_twice(client, database, rsa_file):
    file_id, aes_key, key_size = rsa_file
    select = "select * from files where id = %s"
    # upgrade once, and remember how the file looks
    client.post(f"/files/{file_id}/upgrade")
    first = database.execute(select, (file_id,)).fetchone()
    # upgrade again
    answer = client.post(f"/files/{file_id}/upgrade")
    assert answer.json()["message"] == "This file was already upgraded"
    # the file is exactly the same, and history still has one row
    assert database.execute(select, (file_id,)).fetchone() == first
    assert len(database.execute("select * from upgrades").fetchall()) == 1

# upgrading a file that doesn't exist gives "not found"
def test_upgrade_missing(client, database):
    # the database is empty, so no id exists
    assert client.post("/files/1/upgrade").status_code == 404